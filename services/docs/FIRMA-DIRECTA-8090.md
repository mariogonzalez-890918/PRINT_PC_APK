# Firma directa en celulares · puerto 8090

Actualización: `MiPan-Servicios-8090-Firma.exe`.

En el servidor, cierra la versión anterior y copia el nuevo EXE a la misma
carpeta que contiene `Datos-ServiciosMiPan`. Abre únicamente el nuevo EXE.
Conserva completa esa carpeta: incluye la base de datos, la clave interna,
las evidencias y los documentos. No reinstales ni inicialices cuentas.

En el celular de Mario o Antonio, abre http://10.82.173.226:8090 e inicia
sesión. Abre la hoja, guarda sus cambios y déjala en «Resuelto, pendiente
de firma». Pulsa «Firmar en este celular» y entrega el teléfono al receptor
para que revise la hoja, escriba su nombre, acepte la confirmación y firme
con el dedo. Después de «Confirmar y firmar», espera «Firma registrada
correctamente». Puedes descargar el PDF y volver a hojas de servicio.

La aplicación ya no muestra ni genera códigos QR. Los PDF anteriores se
conservan intactos; los nuevos incluyen un enlace de verificación.
Los enlaces de firma existentes siguen sujetos a su vigencia y uso único.

## Causa y corrección

La pantalla `?sign=…` se carga antes de inicializar el panel autenticado.
Por ello `web/main.tsx` mantenía vacío el token CSRF en memoria, aunque el
navegador enviaba la cookie HttpOnly `sid` del técnico. `server/auth.ts`
rechazaba el POST porque `X-CSRF-Token` no coincidía con `session.csrf`.

`web/sign-session.ts` consulta `/api/auth/me` sin caché justo antes del
envío y recupera el token de la sesión actual. Solo 401 significa que no
hay sesión: en ese caso se mantiene el mecanismo de enlace aleatorio,
con vencimiento, revocación y uso único. Otros fallos detienen el envío
y conservan el dibujo en pantalla. No se excluye la firma del middleware
CSRF ni se relajan CORS, orígenes o autenticación.

`web/main.tsx` abre la firma directamente en el mismo celular y origen,
`web/sign-ui.tsx` permite volver al panel, `server/services.ts` deja de
generar el QR y `server/documents.ts` usa un enlace de verificación.

Pruebas: token de sesión renovado, firma anónima, errores de sesión,
rechazo de CSRF ausente y origen ajeno, firma autenticada correcta,
rechazo de reutilización, PDF, persistencia y respaldo/restauración con
el EXE real en datos temporales. No se cambian contraseñas ni datos del
servidor del usuario durante estas pruebas.
