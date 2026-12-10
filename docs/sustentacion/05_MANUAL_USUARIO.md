# Manual de usuario — PlomApp

> **Dirigido a:** clientes, técnicos y administradores que usan PlomApp.
> **Aplicación web:** https://plomaap-react.vercel.app
> **Soporte:** usa el correo registrado en la plataforma o contacta al
> administrador.

---

## 1. ¿Qué es PlomApp?

PlomApp conecta a **clientes** que necesitan un servicio del hogar (plomería,
electricidad, etc.) con **técnicos** disponibles. El cliente agenda una cita,
el técnico la atiende y ambos pueden consultar el historial. El **administrador**
gestiona usuarios, servicios y citas.

La aplicación funciona en el navegador; no necesitas instalar nada.

---

## 2. Roles y permisos

| Rol | Puede hacer |
|---|---|
| **Cliente** (`customer`) | Registrarse, iniciar sesión, buscar servicios, agendar y cancelar citas, guardar direcciones y favoritos, subir evidencias, gestionar hogares |
| **Técnico** (`technician`) | Ver su perfil, disponibilidad, agenda y citas asignadas; actualizar el estado de una cita; subir evidencias |
| **Administrador** (`admin`) | Ver el dashboard, crear/editar/eliminar usuarios, gestionar citas y servicios |

> Si intentas entrar a una sección que no corresponde a tu rol, verás un mensaje
> de acceso denegado (403).

---

## 3. Primeros pasos

### 3.1 Crear una cuenta

1. Entra a https://plomaap-react.vercel.app.
2. Haz clic en **Registrarse**.
3. Completa nombre, correo, contraseña y teléfono.
4. Acepta los términos y envía el formulario.
5. Revisa tu correo: recibirás un enlace de verificación.
6. Haz clic en el enlace. Si no llega, usa **Reenviar verificación**.

**Requisitos de contraseña:** mínimo 8 caracteres, con mayúscula, minúscula y
número (según `api/utils/validators.py`).

### 3.2 Iniciar sesión

1. Haz clic en **Ingresar**.
2. Escribe correo y contraseña.
3. Selecciona tu rol si la pantalla lo pide (cliente/técnico).
4. Pulsa **Entrar**.

También puedes:

- **Continuar con Google**, si tu cuenta usa ese método.
- **Usar una passkey** (huella/rostro o llave de seguridad) si la registraste.

> Si olvidaste la contraseña, usa **¿Olvidaste tu contraseña?** y sigue el
> enlace del correo.

---

## 4. Flujo del cliente

### 4.1 Buscar un servicio

1. En la pantalla principal, escribe lo que necesitas (por ejemplo, "fuga de
   agua") o navega por categorías.
2. Revisa la descripción, el precio estimado y la disponibilidad.
3. Selecciona el servicio.

### 4.2 Agendar una cita

1. Pulsa **Agendar**.
2. Elige **fecha** y **hora** entre los horarios disponibles.
3. Selecciona un **técnico** o deja que el sistema asigne el mejor disponible.
4. Elige o registra la **dirección** del servicio.
5. Revisa el resumen y confirma.

**Qué pasa después:**

- Recibes una confirmación en pantalla y por correo.
- La cita queda en estado **Programada**.
- Si el horario se ocupa mientras confirmas, verás un aviso y deberás elegir
  otro horario (es una protección contra doble reserva).

### 4.3 Ver y gestionar mis citas

1. Abre **Mis citas**.
2. Filtra por estado: programada, en progreso, completada, cancelada.
3. Puedes ver el detalle, reprogramar (si la política lo permite) o cancelar.

### 4.4 Subir una evidencia

1. Abre la cita.
2. Pulsa **Subir evidencia**.
3. Selecciona una foto (PNG, JPG, JPEG, WebP o GIF, máximo 10 MB).
4. Confirma. La foto queda asociada a la cita.

> Solo se aceptan imágenes reales; el sistema verifica el contenido del archivo,
> no solo el nombre.

### 4.5 Direcciones y favoritos

- **Direcciones:** agrega, edita o elimina direcciones y marca una como
  predeterminada.
- **Favoritos:** guarda técnicos o servicios para encontrarlos rápido.

### 4.6 Hogares (opcional)

Si usas la sección **Hogares**, puedes registrar tu vivienda, sus habitaciones y
sus equipos (por ejemplo, "calentador del baño") para que el técnico llegue con
contexto.

---

## 5. Flujo del técnico

1. Inicia sesión con tu cuenta de técnico.
2. Revisa **Mi agenda** para ver las citas asignadas.
3. Consulta **Disponibilidad** y actualiza tus horarios si es necesario.
4. Al iniciar el servicio, cambia el estado a **En progreso**.
5. Al terminar, marca **Completada** y sube la evidencia.
6. Revisa tu **perfil** para mantener actualizados tus datos y servicios.

> Si no ves citas, revisa que tu perfil esté activo y que tu disponibilidad
> cubra la fecha consultada.

---

## 6. Flujo del administrador

1. Inicia sesión con una cuenta `admin`.
2. Abre **Dashboard**: verás métricas de usuarios, citas y servicios.
3. En **Usuarios** puedes:
   - Crear usuarios.
   - Editar datos y roles.
   - Activar/desactivar cuentas.
   - Eliminar usuarios (con confirmación).
4. En **Citas** puedes cambiar el estado y reasignar técnicos.
5. En **Servicios** puedes revisar el catálogo y sus categorías.

> El administrador no puede mergear cambios de código; eso se hace por Pull
> Request en GitHub (ver manual técnico).

---

## 7. Mensajes frecuentes y qué hacer

| Mensaje / código | Significado | Qué hacer |
|---|---|---|
| **401 — Authentication required** | No hay sesión o el token expiró | Inicia sesión de nuevo |
| **401 — User account is not active** | Cuenta desactivada o sin verificar | Verifica tu correo o contacta al admin |
| **403 — Access denied** | Tu rol no permite esa acción | Usa la cuenta correcta |
| **404 — Resource not found** | La cita/servicio no existe | Actualiza la página y revisa el enlace |
| **409 — SLOT_UNAVAILABLE** | El horario se ocupó | Elige otro horario o técnico |
| **400 — Bad request** | Datos incompletos o inválidos | Revisa el formulario (correo, teléfono, fecha) |
| **429 — Too many requests** | Demasiados intentos seguidos | Espera un minuto y vuelve a intentar |
| **500 — Server error** | Fallo interno | Reintenta; si persiste, avisa al soporte |
| **No llega el correo** | Filtro de spam o SMTP | Revisa spam y usa "Reenviar verificación" |

---

## 8. Preguntas frecuentes

**¿Puedo cancelar una cita?**
> Sí, desde **Mis citas**, si la cita aún no está en progreso. Revisa la política
> de cancelación mostrada en la pantalla.

**¿Puedo tener varias direcciones?**
> Sí. Marca una como predeterminada para agilizar futuras citas.

**¿Cómo sé que mi pago se registró?**
> La plataforma gestiona la agenda y el servicio; si el flujo incluye pago, verás
> el comprobante en el detalle de la cita. Para dudas, contacta al administrador.

**¿Puedo usar la app en el celular?**
> Sí, es una web responsive; puedes abrirla en el navegador del teléfono.

**¿Qué hago si subo la foto equivocada?**
> Contacta al técnico o al administrador para reemplazarla; la evidencia queda
> asociada a la cita.

**¿Mis datos están seguros?**
> Las contraseñas se guardan cifradas con bcrypt, la sesión usa JWT y todo el
> tráfico va por HTTPS. No compartas tu contraseña ni tu enlace de verificación.

**¿Por qué me pide verificar el correo?**
> Para confirmar que la cuenta es tuya y poder enviarte notificaciones de citas.

**¿Puedo entrar con Google?**
> Sí, si el administrador configuró el inicio de sesión con Google. Usa
> **Continuar con Google** en la pantalla de ingreso.

**¿Qué es una passkey?**
> Una forma de iniciar sesión sin contraseña usando la huella, el rostro o una
> llave de seguridad. Se configura desde tu perfil.

---

## 9. Buenas prácticas

- Usa una contraseña única y no la compartas.
- Verifica tu correo apenas te registres.
- Revisa la dirección y el horario antes de confirmar una cita.
- Sube evidencias claras y recientes.
- Cierra sesión en equipos compartidos.
- Si ves actividad extraña, cambia la contraseña y avisa al administrador.

---

## 10. Contacto y soporte

| Tipo de problema | Canal |
|---|---|
| No puedo iniciar sesión | Recuperar contraseña / soporte |
| Error al agendar | Captura de pantalla + fecha/hora + correo |
| Problema con un técnico | Detalle de la cita + descripción |
| Problema técnico de la plataforma | Administrador del sistema |

> Al reportar un problema, incluye: correo de la cuenta, fecha y hora, qué
> intentabas hacer y el mensaje exacto que viste. Eso acelera la solución.
