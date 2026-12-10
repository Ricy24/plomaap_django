# -*- coding: utf-8 -*-
"""Pruebas unitarias del limitador de peticiones (``api/utils/rate_limit.py``).

No necesitan base de datos: usan la cache local de Django y un ``RequestFactory``.
"""
import json
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.http import JsonResponse
from django.test import RequestFactory

from api.utils import rate_limit as rate_limit_module
from api.utils.rate_limit import _client_ip, rate_limit

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def _cache_limpia():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def request_factory():
    return RequestFactory()


def _vista_ok(request):
    return JsonResponse({'ok': True})


def test_client_ip_usa_el_primer_valor_de_x_forwarded_for(request_factory):
    request = request_factory.get(
        '/api/auth/login',
        HTTP_X_FORWARDED_FOR='203.0.113.7, 10.0.0.1',
    )

    assert _client_ip(request) == '203.0.113.7'


def test_client_ip_usa_remote_addr_sin_proxy(request_factory):
    request = request_factory.get('/api/auth/login', REMOTE_ADDR='198.51.100.4')

    assert _client_ip(request) == '198.51.100.4'


def test_client_ip_devuelve_unknown_sin_datos(request_factory):
    request = request_factory.get('/api/auth/login')
    request.META.pop('REMOTE_ADDR', None)

    assert _client_ip(request) == 'unknown'


def test_permite_hasta_el_limite_y_bloquea_la_siguiente(request_factory):
    vista = rate_limit(requests=2, window=60)(_vista_ok)
    request = request_factory.post('/api/auth/login', REMOTE_ADDR='192.0.2.10')

    primera = vista(request)
    segunda = vista(request)
    tercera = vista(request)

    assert primera.status_code == 200
    assert segunda.status_code == 200
    assert tercera.status_code == 429
    cuerpo = json.loads(tercera.content)
    assert cuerpo['error'] == 'Too many requests'
    assert '2 peticiones' in cuerpo['message']


def test_reinicia_el_contador_cuando_termina_la_ventana(request_factory):
    vista = rate_limit(requests=1, window=60)(_vista_ok)
    request = request_factory.post('/api/auth/login', REMOTE_ADDR='192.0.2.11')

    llamadas = {'n': 0}

    def reloj_falso():
        llamadas['n'] += 1
        return 1_000.0 if llamadas['n'] == 1 else 1_061.0

    with patch.object(rate_limit_module.time, 'time', side_effect=reloj_falso):
        primera = vista(request)
        segunda = vista(request)

    assert primera.status_code == 200
    assert segunda.status_code == 200


def test_propaga_argumentos_posicionales_y_con_nombre(request_factory):
    @rate_limit(requests=5, window=60)
    def vista(request, appointment_id, accion=None):
        return JsonResponse({'id': appointment_id, 'accion': accion})

    request = request_factory.patch('/api/appointments/7', REMOTE_ADDR='192.0.2.12')
    respuesta = vista(request, 7, accion='confirmar')

    assert respuesta.status_code == 200
    assert json.loads(respuesta.content) == {'id': 7, 'accion': 'confirmar'}


def test_conserva_el_nombre_de_la_vista_original():
    @rate_limit(requests=1, window=60)
    def mi_vista(request):
        return JsonResponse({'ok': True})

    assert mi_vista.__name__ == 'mi_vista'
