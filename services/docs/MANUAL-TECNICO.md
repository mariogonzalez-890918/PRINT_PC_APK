# Manual técnico

## Arquitectura

React servido por Express con API del mismo origen. Sesiones PostgreSQL de ocho horas, token aleatorio en cookie HttpOnly/SameSite Strict/Secure en producción, hash del identificador en base de datos. Cada mutación autenticada exige CSRF. Middleware valida roles en backend; el técnico solo accede a sus servicios. Bloqueo por cinco intentos fallidos, rate limiting y cambio de contraseña inicial obligatorio. bcrypt con coste 12. Los tokens de recuperación/verificación/firma se guardan como hash SHA-256.

Los modelos Prisma definen usuarios, roles/permisos, sucursales, tipos, equipos, servicios, acciones/materiales/evidencias, solicitudes/firmas/versiones, notificaciones/auditoría/configuración y reserva de integración Zoho. `FolioCounter.upsert` transaccional incrementa el contador anual para construir folios únicos. Actualizaciones de servicio incluyen revisión optimista. Las ediciones revocan enlaces pendientes. Las solicitudes guardan snapshot y hash; la firma consume solicitud y cierra servicio en una transacción. Restricciones únicas impiden firmas repetidas por solicitud y versión.

El trabajador persistente consulta documentos firmados pendientes, crea PDF en exclusiva, registra SHA-256 y crea una fila de cola por destinatario en la misma transacción. Recupera trabajos interrumpidos; la incertidumbre SMTP requiere revisión antes del reintento manual para reducir duplicados. Los intentos normales usan espera exponencial y se detienen al quinto fallo. SMTP no garantiza entrega exactamente una vez ni recepción en buzón. No se revierte la firma por fallos del trabajador. Un PDF existente no se sobrescribe.

Evidencias: imágenes decodificadas y normalizadas con Sharp, límite de píxeles/tamaño, PDF con controles contra contenido activo. No es un antivirus; añade análisis antimalware corporativo si lo requiere tu política. Descargas autenticadas y verificadas por hash, almacenamiento fuera de archivos públicos.

## Operación

Una única instancia de Express y un trabajador; la pausa coordinada de respaldos ocurre en memoria y no soporta múltiples réplicas. No permitas escrituras directas a la base durante un respaldo. Mantén copias independientes y monitoriza espacio, errores PDF, cola SMTP, expiración TLS y disponibilidad PostgreSQL. El ejecutable usa Node SEA como lanzador; aplicación y motores nativos permanecen en carpetas externas del paquete. Es un paquete portable de servidor, no un exe autocontenido.

`.env` se carga al iniciar. Tras restaurar, `recovery.env` recupera secretos de configuración y SMTP; no contiene la conexión de destino. SMTP configurado desde panel se cifra AES-256-GCM con SETTINGS_KEY. Los registros no incluyen tokens, contraseñas ni secretos. La API no permite modificar auditoría ni firmas. Restringe también el acceso SQL: el propietario de PostgreSQL conserva capacidad administrativa.

## Respaldos

El panel detiene nuevas solicitudes mutantes y espera operaciones/worker activos, ejecuta pg_dump custom y copia almacenamiento. Crea manifiesto SHA-256 y secretos de recuperación, comprime y cifra. Las claves y credenciales no se pasan como argumentos a pg_dump/pg_restore, sino como variables de entorno. Los temporales se crean con permisos restringidos, se limpian al completar/fallar y al finalizar la descarga. En Windows aplica ACL a la cuenta de servicio y carpeta temporal.

Restaurar requiere servidor parado, PostgreSQL compatible y destino vacío. Primero autentica el cifrado y comprueba rutas/tipos/tamaño/manifest; luego ejecuta pg_restore con una transacción, sin propietario/ACL originales, copia archivos y escribe recovery.env. Conserva el dominio público cuando migres para mantener QR previos. Después de migrar configura backups de nuevo y prueba restauración.

Una interrupción posterior al commit de PostgreSQL puede dejar una recuperación incompleta de almacenamiento. El comando lo reporta; se debe repetir en un destino vacío. El almacenamiento no es transaccional junto con PostgreSQL. Es obligatorio disponer del espacio para archivo cifrado, archivo comprimido y contenido descomprimido.

## Límites actuales

Zoho: captura manual y URL HTTPS; configuración OAuth 2.0 con refresh token, regiones US/EU/IN/AU y carga explícita del PDF a /api/v1/tickets/{ticket_id}/attachments. Credenciales cifradas; un registro por versión evita repetir un intento incierto. Si falla, revisa el ticket y permite otro intento mediante POST /api/zoho/attempts/{versionId}/clear con confirmedNotAttached:true como administrador. Nunca se hace una sincronización sin credenciales. Android/iPhone/Safari y recepción en correos institucionales requieren pruebas con dispositivos y SMTP reales. No se ha configurado automáticamente DNS, HTTPS, firewall, servicio Windows ni una política de respaldo programado. Las horas del servicio están limitadas al mismo día. Las hojas permiten capturar detalles de equipo o seleccionar inventario activo de la sucursal. El reporte limita filas a 10,000 PDF / 50,000 CSV.

## Fuentes técnicas

- Node SEA: https://nodejs.org/download/release/latest-jod/docs/api/single-executable-applications.html
- Prisma migrate deploy: https://docs.prisma.io/docs/orm/prisma-client/deployment/deploy-database-changes-with-prisma-migrate

## Actualizaciones

Respalda, detén app, reemplaza código/paquete conservando `.env`, `recovery.env` y `data`, revisa migraciones y arranca. No ejecutes `prisma migrate reset` ni `db push` en producción. Nunca borres volúmenes con datos. Revisa dependencias y vulnerabilidades antes de promover una versión.

OAuth oficial: https://www.zoho.com/developer/oauth/web-server-apps/get-access-token.html y https://desk.zoho.com/DeskAPIDocument . Registra la app en la consola Zoho, autoriza scopes Desk.tickets.READ y Desk.tickets.UPDATE con acceso offline y configura client ID, client secret y refresh token. El sistema renueva tokens por el endpoint oficial de la región; no los registra en auditoría.
