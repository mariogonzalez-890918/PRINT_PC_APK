# PRINTER-TAB 1.0.3 · Preparación automática del soporte

Actualización estable para simplificar el soporte nativo de Windows: **actualizar y conectar**. El instalador ya incluye el componente RustDesk y ahora inicia automáticamente su preparación en las PCs vinculadas. No es necesario abrir el menú Preparar esta PC ni capturar direcciones o contraseñas del componente.

## Pasos

1. Actualiza el servidor con `PRINTER-TAB-Servidor-1.0.3.exe`, conservando el mismo usuario Windows y los datos existentes. Abre el panel e inicia el servidor.
2. Desde Inventario → Actualizar PCs envía **1.0.3** a los clientes compatibles, o instala encima el EXE x64/x86 correspondiente.
3. Si Windows solicita autorización de administrador para instalar el componente, autorízala una vez. La preparación continúa automáticamente, registra la PC y conserva el aviso visible de conexión del componente.
4. En Soporte técnico, actualiza la lista y conecta cuando indique **Preparado**. Se conserva la clave remota de TI que ya configuraste; instalar esta actualización no cambia esa clave ni la de PRINTER-TAB.

Cuando el proceso ya tiene permisos de administrador, no necesita pedir otra autorización. Cuando no los tiene, utiliza la autorización normal de Windows; puede utilizarse una cuenta administradora diferente sin copiarle las credenciales de la cuenta de PRINTER-TAB. No se omiten controles de Windows ni se garantiza instalación silenciosa en una PC sin permisos administrativos.

## Qué hace automáticamente

- Comprueba la vinculación antes de configurar el equipo.
- Instala el componente incluido, configura el acceso directo LAN/VPN y la regla restringida del firewall, y comprueba el puerto 21118.
- Registra las direcciones y la credencial propia del equipo en el servidor. La contraseña de TI no se usa como contraseña universal de los destinos.
- Se ejecuta al finalizar el instalador, también en actualizaciones enviadas desde la consola. El panel comprueba pendientes al abrir y después de vincular el equipo.
- Si se pierde la conexión al registrar, reintenta el registro sin repetir la instalación ni volver a pedir elevación.
- Muestra **Configurando automáticamente**, **Esperando autorización Windows**, **Preparado** o el estado que requiere revisión.
- No reinstala un equipo ya preparado ni regenera su contraseña. Conserva las desactivaciones explícitas. No reemplaza automáticamente una instalación previa de RustDesk cuyo registro no pertenece a esta vinculación.
- Evita que se ejecuten dos preparaciones automáticas simultáneas. Si se cancela Windows, no repite la pregunta cada pocos segundos. Puede reintentarse desde **Soporte técnico → Reintentar automática**.

No bloquea el hilo de impresión ni requiere que el administrador escriba contraseñas de Windows dentro de PRINTER-TAB. El soporte usa la misma preparación de conexión directa de 1.0.2 y requiere LAN o VPN común. En datos móviles, conecta primero la VPN.

## Seguridad y compatibilidad

La fase elevada solo recibe una solicitud temporal cifrada con el secreto propio del componente; no recibe tokens de vinculación, sesiones de TI ni la contraseña de PRINTER-TAB. La solicitud tiene vencimiento, permisos de archivo limitados y se elimina al completar o cancelar. La configuración del usuario y el registro se completan en la cuenta Windows original, con DPAPI CurrentUser. No se incluyen contraseñas maestras dentro de los instaladores.

Se conservan impresión, inventario, QR, Servicios, respaldos y controles existentes. El servidor en ejecución se actualiza con su instalador completo durante una pausa de servicio. Los clientes antiguos sin capacidad de actualización requieren la instalación inicial manual. Esta edición corresponde a Windows moderno x64/x86; XP y Windows 7 conservan sus ediciones legacy y no reciben este runtime.

Android continúa con PRINTER-TAB **0.6.7** y el componente oficial **1.5.5** ya publicados. Esta mejora de preparación automática corresponde a las PCs; Android sigue exigiendo instalación autorizada del componente, compartir pantalla y Accesibilidad. No se omiten esos permisos.

## Validación

El informe adjunto documenta las pruebas de preparación, conservación de claves, separación de privilegios, cancelación, vencimiento, cuentas cambiadas y recuperación de registro tras una pérdida de red, además de las regresiones del proyecto. Se utilizan servidor temporal, datos y proveedor simulados. No se instala el motor ni se modifican servicios/firewall reales en la PC de trabajo durante la validación. La autorización de Windows y la conexión final requieren validarse en los equipos de destino.

Referencias de plataforma: [espacios de nombres de objetos Windows](https://learn.microsoft.com/windows/win32/termserv/kernel-object-namespaces), [permisos de archivos con icacls](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/icacls). Componente RustDesk 1.5.5 sin modificar, licencia y fuentes conservadas: [guía de 1.0.2](https://github.com/mariogonzalez-890918/PRINT_PC_APK/blob/main/docs/PRINTER-TAB-1.0.2.md).

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
