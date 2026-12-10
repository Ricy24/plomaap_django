# -*- coding: utf-8 -*-
"""Integrante 4 - Perfil y eventos: normalizacion, upsert y validaciones.

Cubre ``api/services/profile_service.py`` y ``api/services/event_service.py``
con SQLite en memoria. Cada prueba declara el simbolo que ejercita en su
docstring y usa aserciones reales, sin mocks ni atajos.
"""
from datetime import date
from decimal import Decimal

import pytest

from api.models import AppEvent, ProfileAttribute
from api.services.event_service import track_event
from api.services.profile_service import delete_entity_attributes, record_attribute

pytestmark = pytest.mark.unit
pytestmark = [pytestmark, pytest.mark.django_db]


def test_decimal_entero_se_guarda_como_entero():
    """Caso: un decimal sin fraccion registrado en el perfil.
    Entrada: Decimal('12.00') como valor del atributo.
    Esperado: se guarda el entero 12, no el Decimal original.
    Cubre: api/services/profile_service.py::record_attribute
    """
    assert record_attribute('home', 7, 'rooms_count', Decimal('12.00')) is True
    guardado = ProfileAttribute.objects.get(entity_id=7, attribute_key='rooms_count')
    assert guardado.attribute_value == 12
    assert isinstance(guardado.attribute_value, int) is True


def test_decimal_con_fraccion_conserva_decimales():
    """Caso: un decimal con parte fraccionaria registrado en el perfil.
    Entrada: Decimal('7.25') como area aproximada.
    Esperado: se guarda el flotante 7.25 sin perder la fraccion.
    Cubre: api/services/profile_service.py::record_attribute
    """
    record_attribute('home', 8, 'approximate_area', Decimal('7.25'))
    fila = ProfileAttribute.objects.get(entity_id=8, attribute_key='approximate_area')
    assert fila.attribute_value == 7.25
    assert isinstance(fila.attribute_value, float) is True


def test_fecha_se_guarda_en_iso():
    """Caso: una fecha registrada como atributo del hogar.
    Entrada: date(2026, 12, 10) en el atributo 'last_visit'.
    Esperado: se guarda en texto ISO '2026-12-10'.
    Cubre: api/services/profile_service.py::record_attribute
    """
    record_attribute('home', 9, 'last_visit', date(2026, 12, 10))
    fila = ProfileAttribute.objects.get(entity_id=9, attribute_key='last_visit')
    assert fila.attribute_value == '2026-12-10'
    assert isinstance(fila.attribute_value, str) is True


def test_segundo_registro_actualiza_sin_duplicar():
    """Caso: se registra dos veces el mismo atributo de una entidad.
    Entrada: 'type' = 'apartment' y luego 'type' = 'house'.
    Esperado: queda una sola fila con el ultimo valor.
    Cubre: api/services/profile_service.py::record_attribute
    """
    record_attribute('home', 10, 'type', 'apartment')
    record_attribute('home', 10, 'type', 'house')
    filas = ProfileAttribute.objects.filter(entity_type='home', entity_id=10)
    assert filas.count() == 1
    assert filas.get().attribute_value == 'house'


def test_fuente_fuera_del_catalogo_es_rechazada():
    """Caso: una fuente de procedencia que no esta en el catalogo.
    Entrada: source='whatsapp' para un atributo de hogar.
    Esperado: ValueError con el mensaje de fuente no valida.
    Cubre: api/services/profile_service.py::record_attribute
    """
    with pytest.raises(ValueError, match='no valida'):
        record_attribute('home', 11, 'type', 'house', source='whatsapp')


def test_confianza_fuera_de_rango_es_rechazada():
    """Caso: una confianza por encima del maximo permitido.
    Entrada: confidence=1.5 para un atributo valido.
    Esperado: ValueError con el mensaje de rango.
    Cubre: api/services/profile_service.py::record_attribute
    """
    with pytest.raises(ValueError, match='fuera de rango'):
        record_attribute('home', 12, 'type', 'house', confidence=1.5)


def test_eliminar_atributos_devuelve_la_cantidad():
    """Caso: se eliminan todos los atributos de una entidad.
    Entrada: tres atributos, dos de la entidad 13 y uno de la 14.
    Esperado: devuelve 2 y conserva el atributo de la otra entidad.
    Cubre: api/services/profile_service.py::delete_entity_attributes
    """
    record_attribute('home', 13, 'type', 'house')
    record_attribute('home', 13, 'zones', ['bano'])
    record_attribute('home', 14, 'type', 'apartment')
    eliminados = delete_entity_attributes('home', 13)
    assert eliminados == 2
    assert ProfileAttribute.objects.filter(entity_id=14).count() == 1


def test_evento_invalido_no_lanza_sin_strict():
    """Caso: un evento con un tipo que no pertenece al catalogo.
    Entrada: event_type='KEVIN_NO_EXISTE' sin strict.
    Esperado: retorna None y no crea filas en app_events.
    Cubre: api/services/event_service.py::track_event
    """
    resultado = track_event('KEVIN_NO_EXISTE')
    assert resultado is None
    assert AppEvent.objects.filter(event_type='KEVIN_NO_EXISTE').exists() is False


def test_evento_invalido_lanza_en_strict():
    """Caso: un evento invalido registrado en modo estricto.
    Entrada: event_type='KEVIN_NO_EXISTE' con strict=True.
    Esperado: ValueError que menciona el catalogo de eventos.
    Cubre: api/services/event_service.py::track_event
    """
    with pytest.raises(ValueError, match='VALID_EVENT_TYPES'):
        track_event('KEVIN_NO_EXISTE', strict=True)


def test_metadata_vacia_se_guarda_como_dict():
    """Caso: un evento valido sin metadata explicita.
    Entrada: event_type='SERVICE_CLICKED' y metadata=None.
    Esperado: la fila persiste con un diccionario vacio.
    Cubre: api/services/event_service.py::track_event
    """
    evento = track_event('SERVICE_CLICKED', metadata=None)
    assert evento.metadata == {}
    assert AppEvent.objects.get(pk=evento.pk).metadata == {}
