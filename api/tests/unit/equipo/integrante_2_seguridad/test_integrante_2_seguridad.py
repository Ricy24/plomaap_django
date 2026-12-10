# -*- coding: utf-8 -*-
"""Integrante 2 - Seguridad y sesión (ronda base).

Cubre la creación y lectura de tokens JWT (``api/utils/jwt_utils.py``) y los
decoradores de autorización (``api/utils/decorators.py``).
"""
from datetime import datetime, timedelta

import jwt
import pytest
from django.conf import settings
from django.http import JsonResponse
from django.test import RequestFactory

from api.tests.factories import UserFactory
from api.utils.decorators import admin_only, jwt_required_custom, technician_only
from api.utils.jwt_utils import (
    decode_token,
    generate_token,
    get_current_user_id,
    get_token_from_request,
)

pytestmark = pytest.mark.unit


def _request_con_token(user_id, ruta='/perfil/'):
    return RequestFactory().get(
        ruta, HTTP_AUTHORIZATION=f'Bearer {generate_token(user_id)}'
    )


def test_token_lleva_el_id_como_texto():
    """Caso: se genera un token para un usuario.
    Entrada: id 42.
    Esperado: el claim sub es el texto '42'.
    Cubre: api/utils/jwt_utils.py::generate_token
    """
    token = generate_token(42)

    payload = decode_token(token)

    assert payload is not None
    assert payload['sub'] == '42'
    assert isinstance(payload['sub'], str)


def test_token_con_firma_alterada_se_descarta():
    """Caso: se altera el último carácter de la firma.
    Entrada: token válido y token manipulado.
    Esperado: el válido se decodifica y el alterado devuelve None.
    Cubre: api/utils/jwt_utils.py::decode_token
    """
    token = generate_token(7)
    alterado = token[:-1] + ('A' if token[-1] != 'A' else 'B')

    assert decode_token(token) is not None
    assert decode_token(alterado) is None


def test_token_vencido_se_descarta():
    """Caso: token firmado con exp en el pasado.
    Entrada: payload con exp de hace 5 minutos.
    Esperado: decode_token devuelve None; uno vigente sí decodifica.
    Cubre: api/utils/jwt_utils.py::decode_token
    """
    vencido = jwt.encode(
        {'sub': '1', 'exp': datetime.utcnow() - timedelta(minutes=5)},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    assert decode_token(vencido) is None
    assert decode_token(generate_token(1)) is not None


def test_esquema_bearer_ignora_mayusculas():
    """Caso: el encabezado usa BEARER en mayúsculas.
    Entrada: Authorization: BEARER abc.def.ghi.
    Esperado: se extrae el token sin el esquema.
    Cubre: api/utils/jwt_utils.py::get_token_from_request
    """
    request = RequestFactory().get(
        '/perfil/', HTTP_AUTHORIZATION='BEARER abc.def.ghi'
    )

    assert get_token_from_request(request) == 'abc.def.ghi'


def test_token_sin_esquema_se_acepta():
    """Caso: el encabezado trae solo el token, sin Bearer.
    Entrada: Authorization: abc.def.ghi.
    Esperado: se acepta el token tal cual.
    Cubre: api/utils/jwt_utils.py::get_token_from_request
    """
    request = RequestFactory().get('/perfil/', HTTP_AUTHORIZATION='abc.def.ghi')

    assert get_token_from_request(request) == 'abc.def.ghi'


def test_identidad_no_numerica_devuelve_none():
    """Caso: el claim sub no representa un número.
    Entrada: token con sub 'abc' y token con sub '5'.
    Esperado: None para el texto y 5 para el numérico.
    Cubre: api/utils/jwt_utils.py::get_current_user_id
    """
    invalido = jwt.encode(
        {'sub': 'abc'}, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    request = RequestFactory().get(
        '/perfil/', HTTP_AUTHORIZATION=f'Bearer {invalido}'
    )
    valido = _request_con_token(5)

    assert get_current_user_id(request) is None
    assert get_current_user_id(valido) == 5


def test_token_de_usuario_inexistente_responde_401(db):
    """Caso: token válido de un usuario que no existe.
    Entrada: id 999999 sin fila en users.
    Esperado: la vista protegida responde 401.
    Cubre: api/utils/decorators.py::jwt_required_custom
    """
    request = _request_con_token(999999)

    @jwt_required_custom
    def vista(request, user):
        return JsonResponse({'id': user.id})

    assert vista(request).status_code == 401


def test_usuario_inactivo_responde_401(db):
    """Caso: usuario existente con status inactive.
    Entrada: token de un usuario inactivo y de uno activo.
    Esperado: 401 para el inactivo; el activo sí entra.
    Cubre: api/utils/decorators.py::jwt_required_custom
    """
    activo = UserFactory(status='active')
    inactivo = UserFactory(status='inactive')

    @jwt_required_custom
    def vista(request, user):
        return JsonResponse({'id': user.id})

    assert vista(_request_con_token(activo.id)).status_code == 200
    assert vista(_request_con_token(inactivo.id)).status_code == 401


def test_tecnico_no_entra_a_vista_de_admin(db):
    """Caso: un técnico intenta entrar a una vista de administrador.
    Entrada: token de un admin y de un técnico.
    Esperado: el admin entra (200) y el técnico recibe 403.
    Cubre: api/utils/decorators.py::admin_only
    """
    admin = UserFactory(role='admin')
    tecnico = UserFactory(role='technician')

    @admin_only
    def vista(request, user):
        return JsonResponse({'rol': user.role})

    assert vista(_request_con_token(admin.id, '/admin/')).status_code == 200
    assert vista(_request_con_token(tecnico.id, '/admin/')).status_code == 403


def test_cliente_no_entra_a_vista_de_tecnico(db):
    """Caso: un cliente intenta entrar a una vista de técnico.
    Entrada: token de un técnico y de un cliente.
    Esperado: el técnico entra (200) y el cliente recibe 403.
    Cubre: api/utils/decorators.py::technician_only
    """
    tecnico = UserFactory(role='technician')
    cliente = UserFactory(role='customer')

    @technician_only
    def vista(request, user):
        return JsonResponse({'rol': user.role})

    assert vista(_request_con_token(tecnico.id, '/tecnico/')).status_code == 200
    assert vista(_request_con_token(cliente.id, '/tecnico/')).status_code == 403
