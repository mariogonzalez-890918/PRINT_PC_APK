# Módulo Servicios de PRINTER-TAB 0.9.6-beta.4

Esta copia se incorpora en `/servicios/` del puerto 8765; no se ejecuta aparte ni usa el 8090. Ver [migración completa](../docs/SERVICIOS-MIGRACION-BETA.md). Las instrucciones siguientes son la documentación histórica de la aplicación de origen.

# Gestión de Servicios de Sistemas · Grupo Mi Pan

## Nueva edición sin configuración inicial

**`release/MiPan-Servicios-Portable.exe`** inicia desde cero con las dos cuentas indicadas. Copia el EXE y ábrelo: crea automáticamente **Datos-ServiciosMiPan**, guarda allí la clave interna y abre el navegador. No necesita `config.json`, PostgreSQL ni instalar un runtime. Ignora la configuración anterior y conserva sus archivos. Si 8088 está ocupado, selecciona un puerto disponible hasta 8098, coherente con las URL y QR. Mantiene firmas, PDF, roles, logo y respaldos cifrados restaurables sin claves de entorno manuales.

Manual: [portable/LEEME-NUEVO.md](portable/LEEME-NUEVO.md). Construcción: `pnpm package:standalone`. Prueba real del EXE: `pnpm test:standalone`. Las otras ediciones se conservan a continuación como alternativas anteriores.

## Edición portable: abrir un solo EXE

La edición sencilla, como el generador de SKU, es **`release/Servicios-GrupoMiPan.exe`**. No requiere instalador ni PostgreSQL: contiene su motor y crea `data` y `config.json` junto al EXE. Abre automáticamente el navegador en el puerto 8088; otros equipos usan la IP del servidor. Conserva el logo, los perfiles, las hojas, las firmas, los PDF y los controles de seguridad. Los respaldos `.gmpportable` se descargan cifrados desde la aplicación y se restauran arrastrándolos sobre el EXE en una carpeta nueva. Instrucciones completas en [portable/LEEME.md](portable/LEEME.md).

Para construir: `pnpm package:portable` en Windows; el archivo privado de cuentas iniciales se suministra mediante `GMP_INITIAL_ACCOUNTS` (solo hashes bcrypt). Para verificar el EXE construido: `pnpm test:portable`. La edición portable inicia una base SQLite nueva; no conecta ni convierte automáticamente la base PostgreSQL existente y usa otro formato de respaldo.

## Edición PostgreSQL conservada

Aplicación web con servidor para Windows iniciado desde `Servidor-GrupoMiPan.exe`. Los técnicos y firmantes entran desde el navegador; no necesitan instalar el ejecutable en sus equipos o celulares. React/TypeScript, Express, PostgreSQL y Prisma. El logo original proporcionado está en `public/logo-grupo-mi-pan.png`.

## Instalar en servidor Windows

1. Instala PostgreSQL 18 (incluye herramientas `pg_dump` y `pg_restore`) y crea una base vacía `servicios` con un usuario propietario dedicado. No expongas PostgreSQL a internet. Añade la carpeta `bin` de PostgreSQL al PATH o configura `PG_DUMP_PATH` y `PG_RESTORE_PATH` con las rutas completas en `.env`.
2. Copia **toda** la carpeta del paquete `release/Servidor-GrupoMiPan` a una ruta local del servidor, por ejemplo `C:\GrupoMiPan\Servicios`. No uses OneDrive para datos de producción. Conserva juntas las carpetas `runtime`, `node_modules`, `dist`, `dist-server`, `prisma`, `public` y `docs`.
3. Si utilizas las credenciales acordadas, copia el archivo protegido `cuentas-iniciales.json` junto al ejecutable (se entrega por separado y contiene hashes bcrypt, nunca las contraseñas en texto). Ejecuta `Servidor-GrupoMiPan.exe`. La primera vez abre una configuración que solo escucha en `127.0.0.1`, con una URL aleatoria. Introduce la conexión real, URL de acceso, contraseñas iniciales únicas y una clave de respaldos de 20 caracteres o más. Guarda esta última fuera del servidor.
4. El lanzador ejecuta las migraciones, inicializa catálogos/administradores e inicia el servidor en el puerto 3000. Si las herramientas PostgreSQL no están en PATH, actualiza `.env` antes del primer respaldo.
5. Abre la URL configurada. **Mario Edwin González Flores**, `sistemas@grupomipan.com`, es el **Superadministrador**. **Antonio Ismael González Aparicio**, `soporte@grupomipan.com`, es **Técnico de Sistemas** y debe cambiar su contraseña provisional al primer acceso.
6. En **Correo y envíos**, configura SMTP real, prueba la conexión y envía una prueba. Los destinatarios iniciales del documento son `sistemas@grupomipan.com` y `soporte@grupomipan.com`.
7. Quita `ADMIN_SYSTEMS_PASSWORD` y `TECH_SUPPORT_PASSWORD` de `.env` después de inicializar: las contraseñas ya están cifradas mediante bcrypt en PostgreSQL. Restringe la carpeta y los archivos `.env` y `recovery.env` mediante ACL a la cuenta que ejecuta el servidor y administradores.

Para continuidad operativa, configura el ejecutable en el Programador de tareas al inicio del servidor, con una cuenta dedicada, inicio en la carpeta del paquete y reinicio ante fallo. Una sola instancia de la aplicación por base/almacenamiento. El `.exe` es un lanzador de servidor, no un instalador de PostgreSQL ni de HTTPS.

## Acceso web, red y HTTPS

Para acceso externo configura un dominio, DNS y un proxy inverso HTTPS (por ejemplo Caddy con `Caddyfile.example`). Configura `APP_URL=https://tu-dominio`, `NODE_ENV=production` y `TRUST_PROXY=1` **solo** si hay exactamente un proxy confiable. Abre 443 al proxy y limita 3000 a la red privada o localhost. Los QR usan `APP_URL`; `localhost` no funciona desde otros equipos. La captura táctil usa Pointer Events y debe validarse además en los dispositivos Android/iPhone reales de la empresa.

En pruebas locales puedes usar `http://localhost:3000` y `NODE_ENV=development`. No uses ese modo para exponer datos reales por internet. Mantén el servidor encendido para recibir firmas y procesar documentos/correos.

## Desarrollo y compilación del paquete

Requisitos: Node.js 24, pnpm 11 y PostgreSQL. Desde esta carpeta:

```powershell
pnpm install --frozen-lockfile
Copy-Item .env.example .env
# Completa DATABASE_URL y claves con valores propios.
# Genera una clave SETTINGS_KEY: node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
pnpm db:deploy
pnpm init
pnpm build
pnpm start
```

Desarrollo frontend: `pnpm exec vite --host 127.0.0.1`; backend: `pnpm dev`. Producción sirve el frontend compilado desde Express, con el mismo origen.

Para obtener el `.exe`, ejecuta en Windows después de compilar:

```powershell
pnpm package:windows
```

El paquete incluye un runtime de Node y dependencias: distribuye **la carpeta completa**, no solamente el exe. No contiene tus credenciales ni tus datos. El ejecutable generado localmente no tiene firma Authenticode; el administrador puede firmarlo con el certificado de la empresa antes de distribuirlo.

## Respaldar y migrar a otro servidor

Entra como administrador y usa **Respaldos → Descargar respaldo cifrado**. El `.gmpbackup` incluye dump PostgreSQL, todas las evidencias/PDF, firmas en base de datos, usuarios, sesiones, configuración SMTP cifrada y claves de recuperación necesarias. Se cifra con AES-256-GCM y clave derivada mediante scrypt. Conserva la `BACKUP_KEY` por separado: sin ella no se puede restaurar.

Para recuperar en otro servidor:

1. Copia el paquete, instala PostgreSQL compatible y crea una base **vacía**. No inicies el servidor de aplicación antes de restaurar.
2. Copia `.env.example` a `.env`. Configura la conexión del servidor nuevo, `APP_URL`, `DATA_DIR` vacío, `BACKUP_KEY` original y rutas `PG_RESTORE_PATH`/`PG_DUMP_PATH`. La clave SETTINGS_KEY del respaldo se recuperará automáticamente; no necesitas recuperarla manualmente.
3. Con la aplicación detenida, ejecuta `Restaurar.cmd "C:\Respaldos\archivo.gmpbackup"`. Rechaza bases o almacenamiento con datos para evitar sobrescrituras. Comprueba el mensaje de éxito.
4. Conserva el archivo generado `recovery.env`: contiene la clave de configuración y SMTP recuperados. El servidor lo carga al iniciar, sin cambiar la conexión ni URL del nuevo servidor.
5. Ejecuta el `.exe`. Cambia credenciales de base/SMTP si corresponde, valida acceso, PDFs, evidencias y prueba SMTP. Las sesiones del servidor antiguo se invalidan al iniciar en la recuperación. Los QR antiguos apuntan al dominio original: conserva el dominio o emite nuevos enlaces pendientes.
6. Guarda una copia independiente del respaldo y realiza recuperaciones de prueba periódicas.

Si la restauración se interrumpe después de restaurar PostgreSQL pero antes de terminar de copiar archivos, conserva el respaldo, investiga el error y vuelve a un destino vacío para repetir. Nunca ejecutes restauración sobre un servidor en uso. Ver [manual técnico](docs/MANUAL-TECNICO.md).

## Alternativa Docker Compose

Agrega `POSTGRES_PASSWORD` aleatoria sin caracteres de URL a `.env`, configura las demás variables y ejecuta `docker compose up -d --build`. El ejemplo usa PostgreSQL 18, volúmenes persistentes y puerto 3000 ligado a localhost para colocarlo detrás de HTTPS. No elimines volúmenes al actualizar. Para restaurar: detén app, configura una base/volumen vacío y ejecuta `docker compose run --rm app node dist-server/restore.js /ruta/montada/respaldo.gmpbackup`; monta el respaldo y persiste `recovery.env` en la configuración del contenedor de destino antes de arrancar.

## Pruebas y alcance de verificación

```powershell
pnpm test
pnpm test:integration
pnpm build
# En Windows, después de empaquetar:
node tests/windows-package.mjs
```

La integración requiere pg_dump y pg_restore de PostgreSQL 18 en PATH (o TEST_PG_BIN con la ruta bin). Usa PostgreSQL real efímero en un puerto libre de localhost y archivos temporales; no usa tu conexión productiva. Comprueba acceso inicial, folios concurrentes, CSRF, permisos, consumo único de firma concurrente, generación/hash PDF, cola individual, conservación ante error SMTP y respaldo/restauración en base vacía. **No ejecutes las pruebas dentro de una instalación con `recovery.env` real.**

El correo real exige credenciales SMTP y validación de recepción en ambas cuentas. Zoho funciona inicialmente con captura manual; OAuth y adjuntar el PDF al ticket están implementados y requieren credenciales oficiales. No existe sincronización simulada. Consulta [estado de aceptación](docs/ACEPTACION.md), [manual de usuario](docs/MANUAL-USUARIO.md) y [API OpenAPI](docs/openapi.json).

## Aplicar los perfiles corregidos en una instalación existente

Respalda, detén el servidor, actualiza el paquete y copia el archivo protegido `cuentas-iniciales.json` junto al exe. Ejecuta `Servidor-GrupoMiPan.exe --apply-initial-accounts` para aplicar los nombres, roles y contraseñas indicados e invalidar las sesiones anteriores. Después inicia el exe normalmente. La cuenta antigua `soporte@grupomipan.co` se migra a `.com` conservando su ID y servicios; si ya existen ambas, la antigua se desactiva y pierde el rol administrativo. Se audita el cambio. En una base nueva se importan las cuentas iniciales. En una base con usuarios existentes, el arranque normal no modifica cuentas ni contraseñas; únicamente el comando explícito --apply-initial-accounts aplica esas credenciales. Retira y conserva protegido el archivo de cuentas una vez aplicado. No lo incluyas en repositorios ni paquetes públicos.

## Corrección de origen en configuración inicial

El configurador escucha en un puerto temporal independiente de la aplicación. Su formulario exige un token CSRF y valida Origin/Referer y Host contra localhost/127.0.0.1 en **ese puerto temporal**. El error anterior comparaba Origin solo con 127.0.0.1 y rechazaba localhost. La URL de acceso define el origen público posterior y no debe utilizarse como origen del configurador.

En desarrollo local `APP_URL` y `PORT` deben coincidir. Se permiten localhost y 127.0.0.1:3000, además de los dos alias del puerto local configurado. En producción se exige HTTPS y `ALLOWED_ORIGINS` explícito, por ejemplo `ALLOWED_ORIGINS=https://servicios.tu-dominio.com`; APP_URL debe estar incluido. El puerto HTTPS público 443 puede diferir del puerto interno 3000 si existe proxy inverso. No se desactivan CSRF ni SameSite. El guardado prueba PostgreSQL con SELECT 1 y comprueba disponibilidad del puerto antes de escribir .env; nunca sobrescribe una configuración existente. No recrea bases ni modifica contraseñas existentes.

Pruebas: `node --test tests/setup.test.cjs`, `node node_modules/tsx/dist/cli.mjs --test tests/origins.test.ts`, y `node tests/setup-postgres.mjs` con herramientas PostgreSQL 18.6 en TEST_PG_BIN. Esta última usa una base temporal aislada y verifica conservación de cuentas/hashes/datos.
