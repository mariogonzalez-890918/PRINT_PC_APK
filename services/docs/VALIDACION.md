# Validación ejecutada

Entorno: Windows x64, Node 24.19.0. Base temporal PostgreSQL real 18.4; herramientas pg_dump/pg_restore 18.6 de EDB. Sin credenciales ni datos institucionales reales.

- `node node_modules/typescript/bin/tsc --noEmit`: sin errores.
- `node node_modules/prisma/build/index.js validate`: esquema válido, usando conexión de validación sin secretos reales.
- `node node_modules/vite/bin/vite.js build`: compilación frontend correcta.
- `node node_modules/esbuild/bin/esbuild server/index.ts server/init.ts server/restore.ts server/check.ts --bundle --platform=node --format=esm --packages=external --outdir=dist-server`: backend, inicialización y recuperación compilados.
- `node node_modules/tsx/dist/cli.mjs --test tests/core.test.ts`: 5 pruebas aprobadas.
- `node node_modules/tsx/dist/cli.mjs tests/integration.ts`, con TEST_PG_BIN: confirmó ambas cuentas exactas, cambio inicial obligatorio del técnico, folios concurrentes, permisos, CSRF, una sola firma ante solicitudes concurrentes, PDF definitivo/hash, trabajos independientes para ambos correos, conservación tras fallo SMTP y reintento, envío del mismo adjunto mediante transporte controlado, OAuth/adjunto Zoho mediante respuestas controladas, revocación al editar, respaldo cifrado, rechazo de manipulación y recuperación en base vacía con documentos y sesiones invalidadas.
- `pnpm audit --prod`: 0 vulnerabilidades reportadas al ejecutar la revisión.
- `node scripts/package-windows.mjs`: paquete con runtime y dependencias reales, sin junctions de pnpm dependientes del equipo origen.
- `Servidor-GrupoMiPan.exe --check`: runtime, frontend, Prisma, PDF, QR, Sharp, SMTP y respaldo disponibles.
- `node tests/windows-package.mjs`: el ejecutable arrancó realmente contra PostgreSQL vacío, aplicó migraciones, inicializó las cuentas de Mario (superadministrador) y Antonio (técnico) y permitió acceder con ellas; frontend y logo respondieron por HTTP.

El PDF de prueba se renderizó con Poppler y se revisaron ambas páginas; se corrigió un margen detectado durante la revisión. El archivo definitivo incluye firma, logo y QR sin recortes observados.

La vista web integrada no logró adjuntarse en este entorno. No se declara prueba visual completa del frontend, firma física Android/iPhone/Safari ni envío a buzones institucionales reales. SMTP, OAuth Zoho, dominio/TLS y puesta en marcha en el servidor destino deben configurarse y comprobarse. Docker Compose no se ejecutó porque Docker no está instalado en el entorno.

Corrección de origen: 7 pruebas del configurador y 3 de la política de orígenes aprobadas, más 5 pruebas de núcleo. Verificación adicional con el exe real, PostgreSQL 18.6 temporal y datos preexistentes: guardado desde localhost, SELECT 1, puerto configurable, arranque, CORS permitido/rechazado y conservación de cuentas/hashes/datos aprobados. No se usó ni modificó la base del servidor del usuario. Detalles en CORRECCION-ORIGEN.md.
