# PRINTER-TAB 1.0.2 · Ecosistema de soporte técnico nativo

Actualización estable de PRINTER-TAB. Conserva impresión, inventario, QR, Servicios, respaldos, administración de equipos y los visores web anteriores. Añade un panel de **Soporte técnico** en el EXE y en la APK. El escritorio se abre en **RustDesk**, componente independiente oficial incluido; no transmite capturas a través del servidor web de PRINTER-TAB.

## Descargas

- Servidor x64: `PRINTER-TAB-Servidor-1.0.2.exe`.
- PC Windows moderna x64: `PRINTER-TAB-Instalador-1.0.2.exe`.
- PC Windows 10 de 32 bits: `PRINTER-TAB-Instalador-1.0.2-x86.exe`.
- Android: actualización `PRINTER-TAB-Android-0.6.7.apk` y componente nativo adicional `PRINTER-TAB-Soporte-Android-1.5.5.apk`.
- Kit manual de actualización x64/x86 y catálogo directo para enviar **1.0.2** desde Inventario → Actualizar PCs.

El EXE incluye el componente de su arquitectura. Android requiere instalar las dos APK; su sistema pide confirmar la instalación del componente. No se instala nada silenciosamente en Android ni se omiten sus permisos.

## Preparar una PC para recibir soporte

1. Respalda, cierra PRINTER-TAB e instala la actualización encima, con el mismo usuario Windows. En el servidor utiliza el instalador **Servidor**, sin repetir migraciones ni restablecer cuentas.
2. La PC destino debe estar vinculada a PRINTER-TAB. Abre el EXE como administrador una vez con ese mismo usuario vinculado.
3. Pulsa **Soporte técnico → Preparar esta PC → Preparar soporte de ESTA PC**. Se instala RustDesk, se genera una contraseña independiente del equipo y se registra en el directorio central.
4. La preparación configura acceso directo por TCP 21118 para LAN/VPN. Ajusta también las reglas de entrada del mismo componente que pudiera crear su instalador; una regla estrecha añadida por sí sola no restringe otra regla amplia. No desactiva el firewall.

La configuración usa conexión directa y no requiere crear una cuenta pública de RustDesk ni abrir puertos del router hacia Internet. El motor configura sus servidores de encuentro y relevo en loopback para este modo dedicado. Ambos extremos deben compartir LAN o una VPN con rutas entre ellos. Con datos móviles conecta primero la tablet a ZeroTier u otra VPN compatible. Radmin requiere su plataforma compatible; no se incluye un cliente Radmin para Android.

La contraseña del componente se protege con DPAPI en el equipo y en el servidor. La contraseña del correo de TI no se utiliza como contraseña universal de las máquinas. La clave remota se almacena mediante hash con sal; nunca se convierte en contraseña universal de las máquinas. Su token solo autoriza el directorio y la apertura de soporte, sin acceso al inventario, usuarios, respaldos ni cambios de contraseña de PRINTER-TAB. Cambiar la clave remota revoca esos tokens. La sesión del operador se recuerda 30 días mediante un token protegido por Windows, sin guardar su contraseña en texto claro.

RustDesk se instala como servicio independiente para recibir soporte aunque PRINTER-TAB no esté imprimiendo. Conserva su identidad, interfaz e indicador de conexión. El escritorio muestra el usuario/sesión que permite el componente y respeta las políticas de Windows. No se habilita modo de privacidad ni bloqueo de entradas locales.

## Conectar desde una PC

1. En la consola web, dentro de Soporte técnico, abre **Definir / cambiar contraseña de soporte remoto**. Autoriza con tu contraseña ACTUAL de PRINTER-TAB y define una clave remota independiente. También hay un enlace para cambiar la contraseña de PRINTER-TAB; no se cambia por instalar esta actualización.
2. Abre **Soporte técnico** en el panel del EXE y entra con el mismo correo de TI y la nueva contraseña REMOTA.
3. Selecciona el equipo preparado y pulsa **Conectar** o **Enviar / recibir archivos**. La conexión se abre en el cliente nativo. Se prueban las direcciones registradas del destino; ninguna contraseña se envía en los sondeos de disponibilidad.
4. La consola web incluye el directorio y enlaces **Abrir en Soporte técnico** mediante el protocolo registrado `printer-tab://`. El enlace no contiene contraseñas ni sesiones. El EXE valida el servidor y requiere la cuenta autorizada antes de iniciar una conexión.

El registro de auditoría confirma la autorización para abrir el cliente, no que el proveedor haya completado la conexión. Su ventana muestra el resultado real. Los controles y transferencias nativas pertenecen al componente. Permanecen disponibles los controles administrativos de PRINTER-TAB en la consola.

## Dar y recibir soporte en Android

- Para **dar soporte**, abre **Soporte técnico · TI**, instala el componente oficial incluido e inicia sesión con el correo administrador y su contraseña REMOTA independiente. El token se guarda cifrado mediante Android Keystore. La contraseña no se guarda. Selecciona PC o tablet y conecta; el componente también permite transferir archivos con los permisos correspondientes.
- Para **recibir soporte**, abre el componente, configura acceso directo por IP en 21118 y una contraseña permanente propia de al menos 12 caracteres. Habilita compartir pantalla y Accesibilidad. Después vuelve a PRINTER-TAB → Soporte técnico y registra las direcciones LAN/VPN y esa contraseña.
- Android debe autorizar la captura de pantalla; según su versión puede pedirla de nuevo. Su servicio debe estar activo. No se fuerza Accesibilidad ni se evita una confirmación del sistema. Las políticas de batería y almacenamiento del dispositivo también se respetan.
- PRINTER-TAB comprueba la firma del componente Android antes de enviarle una conexión, y utiliza una intención dirigida a su paquete, sin mostrar la contraseña en el portapapeles ni enviarla a otra aplicación.

## Desactivar y reasignar

**Desactivar soporte de ESTA PC** deshabilita nuevas conexiones directas del componente y retira la regla de PRINTER-TAB. Cierra también las sesiones ya abiertas desde el propio componente; cambiar una opción no garantiza cortar una sesión existente. Usa esta opción antes de desinstalar PRINTER-TAB o retirar un equipo. RustDesk es un componente instalado aparte y puede conservar su servicio hasta desinstalarlo desde Windows.

**Retirar registro** elimina las credenciales del directorio central; no corta por sí solo una conexión nativa ya abierta ni cambia una contraseña previamente conocida del componente. Desactívalo o cambia su contraseña también en el destino para revocar esos accesos. En Android detén compartir pantalla en el componente. Al cambiar su contraseña, retira el registro anterior y vuelve a registrar el equipo.

No se migra una bóveda DPAPI a otro usuario Windows como texto claro. Después de mover el servidor a otro usuario o máquina puede ser necesario volver a registrar los componentes nativos. Los respaldos conservan los datos cifrados.

## Alcance y validación

Esta edición moderna del EXE requiere Windows 10/11 o Windows Server compatible. Las ediciones legacy de XP/7 de impresión e inventario se conservan separadas; no se les envía el runtime moderno de esta versión. Android requiere API 26 o posterior para PRINTER-TAB.

La calidad y velocidad reales dependen del dispositivo y de la ruta LAN/VPN. No se promete una velocidad de conexión medida sin probar el hardware real. El informe de publicación indica las pruebas de roles, directorio, secretos cifrados, conexiones y firewall simulados, compilación de x64/x86, APK y firmas. Durante el desarrollo no se instala, ejecuta ni habilita el motor remoto en la PC de trabajo; tampoco se capturan escritorios reales ni se cambian cuentas locales de Windows en las pruebas.

RustDesk 1.5.5 se distribuye sin modificar. Licencia AGPL v3, fuentes e instrucciones con submódulos: [fuente oficial](https://github.com/rustdesk/rustdesk/tree/1.5.5). Procedencia y SHA256: `tools/native-components.json`. Licencia y referencia de código fuente incluidas en `native/` del paquete.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
