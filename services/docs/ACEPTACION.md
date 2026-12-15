# Estado de aceptación

Este archivo distingue implementación de verificación externa. El sistema no debe considerarse liberado a producción hasta completar las pruebas con infraestructura y dispositivos reales.

| Área | Implementación | Verificación |
|---|---|---|
| Autenticación, cuentas iniciales exactas, cambio inicial y permisos | Incluida | Suite automatizada PostgreSQL |
| Servicios, folios transaccionales, mantenimiento/traslado y ticket manual | Incluida | Suite concurrente y validación de datos |
| Firma, almacenamiento, consumo único, versiones y bloqueo de edición | Incluida | Suite concurrente y prueba en navegador pendiente |
| PDF con firma, persistencia y SHA-256 | Incluida | Suite y revisión visual de PDF de prueba |
| Envío independiente a ambos destinatarios | Cola SMTP incluida | Fallo/reintento automatizados; recepción real pendiente de credenciales |
| Respaldo descargable cifrado y restauración en servidor nuevo | Incluida | Recuperación automatizada a PostgreSQL vacío |
| Android / iPhone / Safari y HTTPS público | Interfaz táctil incluida | Pendiente de dispositivos, dominio y TLS reales |
| Paquete Windows exe | Lanzador y empaquetado incluidos | --check y arranque real contra base vacía pasaron; ambas cuentas accedieron |
| Docker Compose | Incluido | No ejecutado en el entorno Windows sin Docker |
| Zoho OAuth y adjunto en ticket | Incluido, acción explícita | Captura manual disponible; credenciales y prueba real pendientes |

Consulta `tmp/qa` para artefactos temporales de prueba. No contienen información institucional real. No incluyas el respaldo de prueba en un paquete de producción.

Comprobaciones ejecutadas: TypeScript sin errores; Vite y esbuild; Prisma validate; cinco pruebas unitarias; integración PostgreSQL con folios/firma concurrentes, permisos/CSRF, SMTP controlado, OAuth/adjunto Zoho controlado, respaldo cifrado, rechazo de manipulación y restauración con invalidación de sesiones; auditoría de dependencias de producción sin vulnerabilidades reportadas. La vista integrada del navegador no logró adjuntarse, por lo que no se declara prueba visual de interfaz ni prueba física de firma móvil.
