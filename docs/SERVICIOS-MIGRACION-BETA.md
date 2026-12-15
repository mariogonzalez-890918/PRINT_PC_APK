# PRINTER-TAB 0.9.6-beta.4 · Servicios integrado

Publicación de prueba separada. La versión estable continúa en 0.9.5; esta beta no se envía mediante la actualización automática de clientes.

## Resultado

Servicios conserva su aplicación React/TypeScript, Express y SQLite, incorporada al mismo instalador del servidor. PRINTER-TAB publica el módulo en **http://IP-DEL-SERVIDOR:8765/servicios/**. El motor interno solo escucha en 127.0.0.1, con un puerto asignado al iniciar; **no utiliza 8090** y no necesita abrir otro puerto en el firewall.

En el servidor indicado:

- LAN: http://192.178.0.220:8765/servicios/
- ZeroTier: http://10.82.173.226:8765/servicios/
- Radmin: http://26.18.148.82:8765/servicios/

La dirección de la VPN debe pertenecer al propio servidor y tener conectividad. No se modifica la APK ni los QR de inventario existentes.

## Antes de cambiar el servidor real

1. Descarga un respaldo de PRINTER-TAB y otro de Servicios desde el 8090. Conserva las contraseñas fuera del proyecto.
2. Prueba primero la beta con copias en un servidor de validación. Los datos reales no vienen incluidos en GitHub ni en el instalador.
3. El instalador es para **servidor Windows x64**; incluye Python, Node y el módulo completo. Los clientes XP/7/32 bits y la APK conservan su edición estable. No instales esta beta como actualización masiva de PCs. La validación de hardware, impresoras, VPN reales y otras versiones de Windows sigue pendiente antes de promoverla a estable.
4. Cierra los programas antes de actualizar. El instalador conserva la recuperación de la versión anterior. Esa recuperación restaura archivos del programa, no devuelve atrás capturas realizadas en las bases de datos.

## Migrar sin reemplazar el origen

1. En el equipo servidor, instala `PRINTER-TAB-Servidor-0.9.6-beta.4.exe` sobre PRINTER-TAB con el mismo usuario Windows. No restablezcas la cuenta.
2. Descarga el respaldo final de Servicios y **cierra su EXE del 8090**. Mientras se valida y copia, nadie debe capturar en la versión anterior.
3. Abre PRINTER-TAB, inicia el servidor y entra en **Inventario → Mantenimientos → Migrar los datos existentes de Servicios** como Superadministrador.
4. Indica la carpeta original **Datos-ServiciosMiPan**, con `data/servicios.sqlite`, `data/.clave-servidor`, documentos y evidencias. La ruta debe existir en el servidor; no es una ruta del celular. También se admite seleccionar su subcarpeta `data`.
5. Pulsa **Validar y mostrar vista previa**. Se comprueban integridad y relaciones de SQLite, clave, cantidades de usuarios/equipos/hojas/versiones/firmas/evidencias/auditoría y las huellas guardadas de documentos y evidencias. Si falta una parte, no se crea una base vacía ni una clave distinta.
6. Revisa las cantidades, escribe **MIGRAR** y pulsa **Migrar copia verificada e iniciar**. Se crea una copia nueva en la carpeta de datos de PRINTER-TAB: `%LOCALAPPDATA%\JADPrint\services-<identificador>`. Se conservan todas las tablas, hashes de contraseña, claves, IDs, folios, firmas, PDF y archivos adicionales. Se compara el contenido completo de las tablas y las huellas de archivos antes de activar el módulo. Una vista previa desactualizada se rechaza.
7. Abre **Servicios y mantenimientos**. Usa las cuentas anteriores de Servicios: la beta no sustituye sus contraseñas ni les aplica perfiles iniciales nuevos. PRINTER-TAB conserva sus propios permisos de inventario e impresión.
8. Compara registros y abre varias hojas, documentos y evidencias. Prueba un respaldo y su restauración con copias. **Deja cerrado el EXE anterior**: el 8090 queda libre al cerrar aquel proceso; el módulo nuevo no lo ocupa.

El origen se conserva intacto como referencia y recuperación. No se escribe una redirección en 8090 porque ocuparía ese puerto. Por eso los enlaces antiguos de firma/verificación que incluyan `:8090` no pueden abrirse en esa dirección cuando se libera: utiliza el mismo enlace cambiando su origen y agregando `/servicios/`, o vuelve a compartirlo desde el módulo. Los enlaces impresos dentro de PDF firmados no se reescriben.

## Credenciales inválidas o cuenta bloqueada (recuperación en beta.4)

Servicios conserva inicialmente las contraseñas de las cuentas anteriores del 8090. Cinco intentos fallidos bloquean una cuenta por 15 minutos. No repitas la migración ni recuperes el archivo de clave para solucionar una contraseña de acceso.

El Superadministrador de PRINTER-TAB puede entrar en **Inventario → Mantenimientos → No puedo entrar: recuperar acceso a Mantenimientos**:

1. Pulsa **Ver cuentas migradas y su estado** y selecciona la cuenta existente.
2. Elige **Solo desbloquear** si conoces su contraseña anterior, o **Establecer una contraseña nueva de Servicios** si necesitas cambiarla. En ese caso captura y repite una contraseña de al menos cuatro caracteres.
3. Escribe **tu contraseña actual de PRINTER-TAB** para autorizar y pulsa **Confirmar recuperación de acceso**.
4. Abre **Servicios y mantenimientos** y entra con el correo seleccionado y su contraseña anterior o la nueva que elegiste, según la acción.

La operación solo está permitida al Superadministrador autenticado y vuelve a verificar su contraseña. No crea usuarios, no reactiva cuentas desactivadas ni cambia roles, hojas, firmas o evidencias. Al cambiar una contraseña se revocan las sesiones y enlaces de recuperación anteriores de esa cuenta. Cuando se restablece la contraseña de otra persona se le solicita cambiarla al entrar. La recuperación queda registrada en auditoría; las contraseñas no se incluyen en las respuestas ni en los registros.

## Acceso denegado al terminar la copia (corregido en beta.3)

La beta.3 elimina el cambio de nombre de carpetas al activar la migración. Crea una carpeta propia con identificador, comprueba todos los registros y archivos y registra esa ubicación en `hub/services-module.json`. Una carpeta `services` que ya exista se conserva sin sobrescribirla.

Si el registro de activación falla, la copia verificada se conserva y el siguiente intento la reutiliza. Una copia interrumpida puede reanudarse desde la misma ubicación mientras el origen no haya cambiado. Un bloqueo de migración impide ejecutar dos migraciones simultáneas. Los datos originales no se eliminan.

Después de instalar beta.3 sobre la beta anterior, valida de nuevo la misma carpeta de origen y pulsa MIGRAR. No borres las carpetas anteriores para intentar resolver el error. Las instalaciones que ya migraron correctamente mantienen la ruta registrada y no necesitan migrar otra vez.

## Si falta .clave-servidor (corregido en beta.2)

La migración puede encontrar `servicios.sqlite` y no encontrar su archivo de clave. No es un error de contraseña de acceso y no hace falta reemplazar la base actual para recuperar la clave.

1. Cierra el EXE anterior y conserva la misma ruta de datos que seleccionaste.
2. Abre **Recuperar clave original si falta .clave-servidor**. Selecciona **Buscar en la configuración anterior**, escribe **RECUPERAR CLAVE** y pulsa **Recuperar y verificar clave original**. Se revisan `config.json`, sus copias y una clave que haya quedado en la raíz. Los candidatos se prueban contra la configuración cifrada; las claves incompatibles o ambiguas no se aplican.
3. Si no hay una clave verificable, selecciona **Recuperar desde un respaldo .gmpportable**. Escribe la ruta de un respaldo de ese mismo servidor que esté guardado en el servidor y su contraseña de respaldo. Esa contraseña puede ser distinta de la contraseña de la cuenta.
4. El respaldo se verifica y se extrae temporalmente; se compara la identidad de la base y se comprueba que su clave lea los datos cifrados actuales. Solo se recupera el archivo original de clave que faltaba. No se reemplaza `servicios.sqlite`, no se genera una clave nueva ni se sobrescribe una clave existente.
5. Pulsa de nuevo **Validar y mostrar vista previa** y continúa con **MIGRAR**.

Sin el archivo, la configuración que lo conserve o un respaldo del mismo servidor, no es posible reconstruir la clave a partir de la contraseña de acceso.

## Equipos y hojas anteriores

En Servicios → **Printer Tab**, revisa las coincidencias por ID patrimonial, SKU/aliases y serie válida con sucursal. El nombre no autoriza una asociación automática. Aplica la revisión únicamente cuando las fichas correspondan; los IDs e historiales anteriores se conservan y las ambigüedades quedan pendientes.

La ficha del activo de PRINTER-TAB incluye **Hojas de servicio · Mantenimientos** para consultar el historial y abrir una nueva hoja con su equipo precargado.

En una hoja existente, un administrador de Servicios dispone de **Asignar esta hoja existente a un equipo**. El cambio se registra con control de versión y auditoría. Se modifica solo su asociación; el documento firmado y sus firmas conservan los mismos bytes y huellas. Los cambios de datos compartidos entre fichas vinculadas se revisan con control de conflictos; no se fusionan filas ni se aplican bajas por una caída de conexión.

## Respaldos y regreso

- PRINTER-TAB conserva su respaldo de impresión/inventario; Servicios conserva su respaldo cifrado `.gmpportable` dentro del módulo. **Descarga ambos** para trasladar todo el servidor.
- La restauración de Servicios se realiza desde su apartado Respaldos. El motor se reinicia bajo PRINTER-TAB y vuelve a pedir la sesión del respaldo. No requiere abrir un segundo EXE.
- Los datos completos migrados y `migration-report.json` quedan en `JADPrint\services-<identificador>`; su configuración está en `JADPrint\hub\services-module.json`. No borres la clave interna.
- Para volver a la versión anterior, detén primero PRINTER-TAB y su módulo y conserva un respaldo de las capturas nuevas. Usa la recuperación del programa o el instalador estable y el respaldo final de cada aplicación. El origen antiguo no incluye lo capturado después de migrar: no lo abras como si fuera la versión actual sin resolver esas diferencias.

## Validación automatizada

Pruebas con datos sintéticos y puertos de retorno local asignados: copia completa y rechazo de origen activo/clave ausente/revisión cambiada; acceso con la cuenta conservada; permisos y CSRF; coincidencias sin duplicados; historial en PRINTER-TAB; reasignación de hoja concluida con PDF y firma intactos; descarga y restauración del respaldo con reinicio; archivos web bajo `/servicios/`; puerto 8090 no utilizado por el módulo. Estas pruebas no migran ni instalan nada en el servidor real.

Compilar el módulo desde `services`: `node ../tools/build_services.mjs`. Compilar el instalador desde la raíz: `tools/build.ps1 -WindowsOnly`. Las dependencias se instalan desde el lockfile; no se incluyen cuentas privadas de aprovisionamiento en el módulo.
