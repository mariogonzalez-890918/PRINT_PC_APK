# PRINTER-TAB

**PRINTER-TAB 1.0.1 estable:** soporte en ventana independiente con canal continuo, imagen más ligera y teclado/ratón sin esperar otra captura. Conserva impresión, inventario, Servicios, envío de archivos y actualización de clientes. [Instalación y uso de la versión estable](docs/PRINTER-TAB-1.0.1.md). Actualiza servidor y PC destino para aprovechar el canal rápido; las guías anteriores permanecen como historial.

**APK Android 0.6.5:** [Descargar actualización](https://github.com/mariogonzalez-890918/PRINT_PC_APK/releases/download/android-v0.6.5/PRINTER-TAB-Android-0.6.5.apk). Servidor y clientes Windows estables: [0.9.5](https://github.com/mariogonzalez-890918/PRINT_PC_APK/releases/tag/v0.9.5).

### Leer etiquetas existentes desde la APK

Instala 0.6.5 sobre la APK anterior, sin desinstalar. Abre **Leer QR de inventario** y apunta la cámara al QR: se detecta automáticamente, sin pulsar un disparador ni guardar fotos. También puedes elegir una imagen o pegar su enlace. También puedes compartir el enlace como texto con **PRINTER-TAB · Leer QR por VPN**. La APK comprueba las rutas antes de abrir la ficha pública en el navegador, sin pedir acceso a la consola:

1. LAN: `http://192.178.0.220:8765`.
2. ZeroTier: `http://10.82.173.226:8765`.
3. Radmin: `http://26.18.148.82:8765`.

Mantiene LAN si responde. Cada intento dura hasta 5 segundos; las direcciones se pueden editar dentro del lector. La VPN correspondiente debe estar conectada y permitir llegar al servidor. No modifica enlaces, identificadores, asignaciones ni estados de los QR ya impresos. La comprobación usa el endpoint público de servidor **0.9.4 o posterior**; comprueba el token QR y la identidad del servidor cuando la APK está vinculada. No envía credenciales de la cuenta al leer la etiqueta. Al abrir la ficha usa la ruta comprobada y desactiva el cambio automático web para esa visita.

El lector abre la cámara dentro de PRINTER-TAB y analiza la vista previa en vivo, sin guardar ni enviar fotografías. Solicita permiso de cámara al usarlo e incluye linterna cuando el dispositivo la admite. Al detectar una etiqueta válida detiene la cámara y comprueba las rutas antes de abrir la ficha. La lectura funciona sin servicios de Google. Abrir la cámara normal del teléfono y entrar directamente al enlace `.220` sigue dependiendo de que esa dirección sea accesible: usa el lector de PRINTER-TAB para probar las alternativas antes de abrir el navegador.

Compilación: `tools/build.ps1 -AndroidOnly`, con la clave de firma original fuera del repositorio. Pruebas aisladas: `tools/test_android_qr.ps1` y `tools/test_android_routing.ps1`. Se verifican imágenes QR y fotogramas NV21 (horizontal, vertical e invertido), rutas, identidad, límite de tiempo y firma; la cámara y las VPN reales requieren validación en un teléfono.

Aplicaciones gestionadas, desarrolladas y administradas por **Área de TI GMP · [sistemas@grupomipan.com](mailto:sistemas@grupomipan.com)**.

Servidor central de administración, agentes Windows y APK Android. El correo identifica la cuenta; cada PC, tablet o celular se une mediante un **código de registro completo PT3...**, de un solo uso y con vigencia de 15 minutos. Los clientes no necesitan escribir la IP.

## Descargar e instalar

Los archivos están en [Releases](https://github.com/mariogonzalez-890918/PRINT_PC_APK/releases):

- **PRINTER-TAB-Instalador-0.6.3-x86.exe**: Windows 10 de 32 bits (también puede ejecutarse en Windows x64). Incluye panel, Python, Pillow y motor PDF de 32 bits.
- **PRINTER-TAB-Instalador-0.6.3.exe**: Windows x64. Incluye Python, las librerías, panel gráfico, icono y motor de impresión. No requiere instalar Python o Docker por separado. Se instala en las PCs cliente y, si se utiliza una PC Windows como servidor, en ella también.
- **PRINTER-TAB-Android-0.6.5.apk**: Android 8 o posterior para tablets y celulares. Se instala encima de la APK anterior con la misma firma y el paquete `com.jad.print` para conservar la vinculación.

El instalador Windows todavía no tiene certificado de firma de editor. La APK está firmada para instalación directa, fuera de Play Store. La versión es inicial y requiere validar la impresión física en los modelos concretos de impresora.

## Servidor, red y datos móviles

El servidor conserva la cuenta, registro de equipos, permisos, cola de documentos e inventarios. Las impresoras permanecen conectadas a sus PCs. El EXE de cada PC consulta al servidor y entrega los trabajos al controlador de Windows mediante conexiones salientes.

Funciona con una dirección del servidor que sea accesible desde los equipos:

- **Red local:** IP del servidor y TCP 8765 permitido entre las redes Wi-Fi/cableadas.
- **ZeroTier, Radmin u otra VPN:** IP de la red virtual y rutas/firewall que permitan TCP 8765. La VPN debe incluir al dispositivo y permitir comunicación con la PC servidor.
- **Datos móviles sin VPN:** servidor público por HTTPS. No hace falta comprar un dominio propio; un alojamiento puede entregar su propia dirección HTTPS. Un servidor que solo tenga IP privada necesita publicación, enrutamiento o un servicio intermedio para ser accesible desde Internet.

El código de registro incluye las direcciones de conexión configuradas por el administrador. No es una redirección por correo ni atraviesa por sí solo NAT, firewalls o redes aisladas. El alojamiento público no viene contratado ni activado en esta entrega.

### LAN, ZeroTier y Radmin sin cambiar de cuenta

Actualiza el servidor, los EXE clientes y la APK a 0.6.0. En **Servicio central y registro** pulsa **Detectar LAN y VPN**, revisa las direcciones del propio servidor y pulsa **Guardar direcciones LAN / VPN**. Puedes escribir hasta 12 direcciones, una por línea. Ejemplo:

```text
http://192.168.0.10:8765
http://10.20.30.40:8765
http://26.10.20.30:8765
```

Son rutas alternativas al **mismo servidor**, no tres servidores distintos. Los códigos nuevos incluyen todas y una identidad persistente del servidor. El cliente elige una ruta disponible y guarda la lista para cambiar entre LAN y las VPN sin introducir otra IP ni registrarse de nuevo cada vez. Debe existir conectividad real y autorización de firewall para TCP 8765 en cada ruta que se vaya a usar.

Los clientes ya registrados reciben la lista y la identidad cuando vuelven a conectarse con el servidor actualizado (el EXE al consultar personalización o hacer heartbeat; Android al actualizar impresoras o hacer heartbeat). Deben alcanzar al menos la dirección que ya tenían para recibir esa actualización. Si esa dirección dejó de existir antes de actualizar, vincúlalos con un código nuevo; no borres envíos sin confirmar sin revisar antes la cola.

Los cambios de dirección mantienen el identificador del documento pendiente y sus opciones. Una respuesta HTTP que retira permisos no se sortea probando otra red. Antes de enviar credenciales a una dirección alternativa se verifica que corresponde al mismo servidor. Las operaciones que consumen códigos o reclaman un trabajo se envían una sola vez después de seleccionar una ruta: si su respuesta se pierde, no se repiten automáticamente como si fueran una impresión nueva.

## Cambiar de servidor, respaldo y restablecimiento

Antes de restablecer un cliente, retira sus colas virtuales con **Impresoras en Windows → Quitar** si ya no se usarán.

El EXE incluye **Cambiar servidor / restablecer** y **Respaldo / restaurar / limpiar**. Estas operaciones son locales al perfil de Windows y requieren confirmar; instalar una actualización no limpia nada automáticamente.

Para trasladar la cuenta a otro servidor:

1. Revisa los trabajos pendientes y las colas Windows. En el equipo anterior abre **Respaldo / restaurar / limpiar**, elige `EXPORTAR` y guarda un ZIP nuevo. Se detienen los servicios iniciados por ese panel. También puedes descargarlo como administrador con **Descargar respaldo del servidor** en la consola.
2. Copia el ZIP a una memoria USB o al servidor nuevo. Contiene la cuenta (incluida contraseña cifrada mediante hash), inventarios, configuración e historial. No incluye PDFs pendientes ni credenciales del agente cliente ni la clave de firma de Android. Conserva el archivo en un lugar protegido.
3. Instala el EXE en el servidor nuevo. Sin crear otra cuenta, abre **Respaldo / restaurar / limpiar**, elige `RESTAURAR`, escribe `RESTAURAR` en confirmación y selecciona el ZIP. Requiere configuración local vacía. Para dejarla vacía, **Cambiar servidor / restablecer → Todo** con confirmación `RESTABLECER` guarda primero un respaldo local de los datos anteriores.
4. Inicia el servidor y abre Administración con el correo y la contraseña restaurados. En **Servicio central y registro** guarda `http://IP-VPN-DEL-SERVIDOR:8765` usando la dirección de ZeroTier o Radmin del equipo nuevo. Todos los clientes deben poder alcanzar esa dirección y el puerto TCP 8765. `localhost` puede usarse en el propio servidor, pero no para vincular otros equipos.
5. La restauración deja desactivados los equipos anteriores, retira permisos y códigos/sesiones anteriores, conserva inventarios y detiene trabajos que estaban pendientes. Genera códigos nuevos para cada PC/móvil y asigna sus impresoras otra vez. En PCs cliente usa **Cambiar servidor / restablecer → Solo cliente**, luego **Unir con código**, **Compartir impresoras** e **Iniciar impresión**. En Android desvincula y registra con un código nuevo; revisa primero sus trabajos pendientes.
6. Cuando hayas comprobado el respaldo, en el origen elige `LIMPIAR`, confirma `BORRAR ORIGEN` y selecciona el ZIP externo. La aplicación verifica que el respaldo corresponde a la cuenta y que sus tablas coinciden con el estado actual antes de eliminar cuenta, inventarios, configuración de cliente, documentos pendientes y personalización activos de ese perfil. Si hubo cambios posteriores, exporta un respaldo nuevo con los servicios detenidos. No se eliminan impresoras/controladores Windows, archivos ZIP ya exportados, respaldos locales previos, datos de otros perfiles ni trabajos ya entregados a Windows. La operación no realiza borrado forense del disco.

Si prefieres empezar sin conservar la cuenta anterior, usa **Cambiar servidor / restablecer → Todo** y crea una cuenta nueva en el equipo servidor. Se conserva un respaldo local en `%LOCALAPPDATA%\PRINTER-TAB-Respaldos`. El restablecimiento solo cliente conserva el servidor local; el restablecimiento total también retira su cuenta y base de datos activas. La clave de firma de Android, si existe en un equipo de desarrollo, se conserva siempre.

## Registrar los equipos

1. En la PC que será servidor abre el acceso directo **PRINTER-TAB**, pulsa **Crear servidor (TI)** y crea la cuenta por correo. Contraseña de 4 a 200 caracteres. No hay credenciales predeterminadas.
2. Mantén el panel abierto e inicia el servidor. La X minimiza a la bandeja; **Salir** detiene los componentes iniciados desde ese panel.
3. Pulsa **Abrir administración** e inicia sesión. En **Servicio central y registro** configura una vez la dirección accesible del servicio, si se usará una dirección pública o una IP VPN específica. Vacío utiliza las direcciones locales detectadas. No escribas `localhost` como dirección destinada a otros equipos.
4. Genera un código con **Registrar PC** o **Registrar móvil** y copia el código PT3 completo. Cada equipo necesita un código distinto.
5. En una PC cliente pulsa **Unir con código**, introduce el correo, el código completo y su nombre. En Android introduce correo, nombre y código completo. No se solicita la IP en estos formularios.
6. En cada PC con impresoras instala antes su controlador de Windows y pulsa **Compartir impresoras**. Inicia su agente de impresión. El servidor, si también tiene impresoras, debe registrarse como una PC con su propio código de PC.
7. En la consola, dentro de cada PC, decide cuáles impresoras quedan habilitadas para compartir. Después, en **Asignar impresoras a PCs y móviles**, marca las que puede utilizar cada equipo y guarda. Los permisos se comprueban en el servidor.
8. En Android pulsa **Activar impresión de Android** y habilita **PRINTER-TAB** una sola vez. Después utiliza **Imprimir** desde Chrome u otra aplicación compatible: abre **Todas las impresoras** y elige **PC · impresora**. No necesitas abrir la APK para cada trabajo. La APK también permite elegir un archivo o recibir PDF/imagen mediante Compartir. El EXE tiene **Imprimir archivo** para enviar documentos a impresoras de otra PC. Cada equipo ve únicamente sus impresoras autorizadas.

## Sucursales y áreas desde la consola web

En **Asignar impresoras a PCs y móviles**, abre un equipo y elige su sucursal: **EJIDOS, SAN PABLO, EJE8 o CUAUTITLAN**. Captura **ÁREA** manualmente (hasta 80 caracteres) y pulsa **Guardar datos del equipo**. También puedes editar ambos datos desde Inventario. Los equipos existentes comienzan en **Sin sucursal**, con el área vacía.

Para mover varios equipos juntos, marca **Seleccionar para asignar sucursal** dentro de sus tarjetas, elige la sucursal en el control superior y pulsa **Asignar sucursal a seleccionados**. Esta acción conserva el área de cada equipo. Las secciones Computadoras y Asignar impresoras agrupan los equipos por sucursal en bloques contraíbles.

El inventario muestra Sucursal y Área, permite filtrar por sucursal y exporta ambas columnas en las hojas Equipos y Componentes del Excel completo. Ambos datos permanecen en el servidor, sobreviven a auditorías y se incluyen en los respaldos. Cambiar la sucursal no cambia los permisos de impresión. Solo el administrador puede editar estos campos desde la consola web; no se capturan en el panel Windows. Actualiza el servidor a 0.6.1 y recarga la consola; no necesitas volver a registrar equipos.

## Consola con secciones contraíbles

Cada sección y cada equipo se pueden abrir o contraer desde su encabezado. **Contraer todo** y **Expandir todo** permiten cambiar la vista completa. El navegador conserva qué secciones dejaste abiertas al actualizar; contraer una sección no elimina las selecciones de impresoras.

## Impresoras en el menú Imprimir de Windows

El EXE incluye **Impresoras en Windows**. Permite instalar las impresoras asignadas como colas IPP locales con nombres **PRINTER-TAB - PC origen - impresora**, visibles desde Word, Excel, Chrome y otras aplicaciones que imprimen mediante Windows. Usa el controlador IPP incluido en Windows; no instala controladores de terceros en el cliente. Requiere Windows 10 actualizado con la interfaz `Add-Printer -IppURL` (21H2/22H2) o Windows 11 actualizado. El EXE comprueba esa interfaz antes de modificar colas.

1. Actualiza servidor, PCs de origen y PCs cliente al EXE 0.6.0. Cierra versiones anteriores con **Salir** antes de actualizar.
2. En la PC de origen usa **Compartir impresoras** para publicar las instaladas físicamente o conectadas a ella. El administrador habilita la impresora, la marca para la PC cliente y pulsa **Guardar asignación**.
3. En la PC cliente inicia impresión y abre **Impresoras en Windows → Instalar / actualizar impresoras asignadas**. Revisa los nombres y autoriza la solicitud de administrador de Windows. La instalación puede tardar mientras Windows prepara su controlador IPP.
4. En Word o Chrome abre de nuevo el diálogo **Imprimir**, selecciona la cola PRINTER-TAB y envía el documento. Mantén abierto el agente en el cliente y en la PC de origen. La PC cliente recibe PDF, PWG Raster o JPEG desde Windows y conserva el identificador al reenviar al servidor central por LAN/VPN.
5. Para retirar las colas de este perfil, usa **Impresoras en Windows → Quitar**. Solo retira colas creadas bajo el nombre y perfil de PRINTER-TAB. Al instalar/actualizar también retira sus colas que ya no están autorizadas; los permisos se siguen comprobando en el servidor al enviar cada trabajo.

El puente escucha únicamente en `127.0.0.1`, en un puerto local persistente entre 20000 y 29999; no abre ese puerto a la LAN/VPN. No se utiliza SMB ni se comparte la contraseña Windows de la PC origen. No publica sus propias colas virtuales como si fueran impresoras físicas, para evitar ciclos.

La cola ofrece A4, Carta, ticket de 80 × 200 mm y ticket de 58 × 200 mm, 300 dpi, color/monocromo y una cara. Para tickets selecciona su tamaño y configura el controlador de la impresora física en la PC origen. Otras longitudes, opciones del fabricante, corte y cajón no se detectan automáticamente. El PWG Raster se convierte en PDF con compresión sin pérdida, una página a la vez, con límites de 100 páginas, 25 megapíxeles por página, 64 MB de entrada y 25 MB de PDF final. La cola local admite 100 trabajos activos y hasta 512 MB de documentos guardados.

Cancelar intenta detener un trabajo que aún no fue entregado a la PC origen. Cuando ya lo tiene el controlador, revisa su cola de Windows; el historial no certifica salida física del papel. El almacenamiento y UUID locales sobreviven a reinicios del EXE. Una PC desactivada o un permiso retirado no puede imprimir por una cola que haya quedado instalada.

Esta integración es una versión de pruebas. Se aprobaron 75 pruebas automatizadas y una prueba nativa en Windows 11 (compilación 26300): instalación de una cola temporal mediante el controlador Microsoft IPP, envío de una página sintética desde Windows y recepción de un PDF válido en un servidor aislado, sin imprimir en equipos reales. La cola temporal se retiró al terminar. Quedan pendientes la prueba física de bixo y la validación nativa en Windows 10. No se afirma certificación Mopria ni AirPrint.

### Consulta de impresoras y conexión del agente

La consulta usa `EnumPrintersW` nivel 4 en un proceso aislado, con límite de ocho segundos, sin ejecutar `Get-Printer` ni consultar cada conexión remota. Se realiza en segundo plano: una falla del servicio **Cola de impresión** deja un aviso, conserva la publicación anterior y no interrumpe el heartbeat ni la consulta de impresoras asignadas. Una consulta exitosa vacía sí retira la disponibilidad de las colas que ya no están instaladas. La consola muestra el aviso de cada PC.

**Compartir impresoras** publica las de la PC actual. **Imprimir archivo** usa las asignadas por el servidor; su botón **Actualizar impresoras** recarga los permisos sin cerrar el diálogo. Para que aparezcan en Word/Chrome debes usar **Impresoras en Windows**.

## Impresión desde Android

1. Actualiza el servidor/PCs y la APK a 0.6.0. Conserva la instalación anterior: no desinstales la APK si quieres mantener la vinculación.
2. Vincula el móvil con correo y código si aún no lo está. El administrador debe asignarle las impresoras.
3. En PRINTER-TAB pulsa **Activar impresión de Android**. En los ajustes del sistema activa el servicio **PRINTER-TAB**. Android requiere esta autorización manual una sola vez; la APK no puede habilitarse sola.
4. En Chrome abre la página y utiliza **menú → Compartir → Imprimir** (en algunas apps aparece directamente **Imprimir**). En el selector pulsa **Todas las impresoras** y elige **PC · impresora**. Selecciona páginas, copias, A4/Carta y color/monocromo y confirma en Android.
5. El servicio recibe el PDF generado por Android, conserva su identificador ante cortes de conexión y envía el trabajo a la cola central sin abrir la actividad de la APK. El administrador y el servidor siguen aplicando los permisos.

El servicio ofrece A4 y Carta mediante el controlador Windows, a una cara; no descubre automáticamente capacidades físicas como dúplex, bandejas o corte. El PDF recibido del sistema ya contiene las páginas seleccionadas, por lo que no se aplica el filtro de páginas dos veces. Para tickets y etiquetas utiliza un PDF del tamaño correcto desde la APK y el papel del controlador.

El trabajo permanece en espera si la PC está desconectada. Solo se marca entregado cuando la PC confirma envío al controlador, lo que no prueba salida física del papel. Cancelar en Android detiene un trabajo que sigue en la cola del servidor, incluso si se perdió una respuesta; cuando ya fue entregado a la PC, se indica que hay que revisar la cola Windows. El servicio necesita conexión al servidor por LAN, VPN o Internet; no soluciona por sí solo rutas o firewalls.

Esta entrega incluye Android y Windows. iPhone/iPad requieren una aplicación iOS propia y su distribución firmada; no se incluye una IPA ni integración AirPrint en esta versión.

No es necesario dar la contraseña administradora a cada cliente: se unen con correo y código. Un cliente nuevo comienza sin permisos de impresión. Desactivar una PC, dispositivo o la compartición de una impresora impide nuevos trabajos autorizados por esa condición. Los trabajos ya entregados al controlador requieren revisar la cola Windows.

Para retirar definitivamente un equipo, desactívalo y pulsa **Eliminar equipo**, junto a **Reactivar**, en la consola. Tras confirmar se eliminan su vinculación, inventario, solicitudes de auditoría, impresoras publicadas y permisos asociados; se cancelan sus trabajos todavía en espera y se conserva el historial de impresión. La operación requiere sesión administradora. Si existen trabajos entregados a una PC sin confirmar, primero deben resolverse. Para usar nuevamente el equipo será necesario registrarlo con un código nuevo. No desinstala la aplicación ni elimina controladores de Windows o archivos en el equipo remoto.

## Auditoría de PCs, tablets y celulares

En **Inventario / Excel** del EXE o en **Auditoría de equipos** de la consola:

- **Solicitar auditoría** envía una solicitud al equipo registrado. Una PC la atiende con su agente activo; un móvil la atiende cuando la APK está abierta, conectada y desocupada.
- Al iniciar el agente actualizado, envía automáticamente una auditoría ampliada si todavía no había enviado ese esquema de inventario. Los reportes anteriores se identifican en la consola; **Ver componentes / diagnóstico** y Excel explican datos no reportados, errores y versión del recopilador. Actualizar solo el servidor no actualiza el agente instalado en otras PCs.
- Windows consulta mediante instrucciones fijas y de solo lectura: fabricante/modelo, sistema, CPU, RAM, discos, placa base y gráficos. Añade número de serie, Service Tag cuando el fabricante lo identifica así, Asset Tag, DDR/DDR4/DDR5 y otros tipos de RAM reportados por SMBIOS, SSD/mecánico, conexión SATA/NVMe y formato M.2 cuando el modelo lo confirma. NVMe no se etiqueta automáticamente como M.2; si Windows no lo informa, se muestra **No disponible**.
- Antivirus: productos registrados en Seguridad de Windows y estado reportado de Microsoft Defender cuando es consultable. Tener un producto registrado no certifica que su protección esté activa. Office: edición/producto y versión instalada de Click-to-Run o MSI, sin abrir Office, consultar claves de licencia ni ejecutar `Win32_Product`. No se confunde una versión interna 16.0 con la edición Office 2016.
- Android reporta fabricante/modelo, sistema, CPU/ABI, procesadores, RAM, almacenamiento interno y pantalla. Las restricciones de Android limitan el acceso a números de serie y otros detalles de hardware. No se piden permisos adicionales para acceder a esos identificadores.
- La APK incluye **Enviar inventario del equipo** para generar un reporte manual.
- **Descargar Excel** exporta las hojas Equipos y Componentes, con fecha de recepción, estado de solicitud y las nuevas columnas de identificación, almacenamiento, RAM, antivirus y Office. Los inventarios antiguos siguen disponibles; solicita una auditoría nueva después de actualizar los agentes para obtener los campos nuevos. Las celdas recibidas de los equipos se guardan como texto cuando corresponde para evitar ejecución de fórmulas.

Los inventarios solo son consultables/exportables por el administrador de esa cuenta. Son datos reportados por los agentes, no una certificación independiente del hardware. No se implementó escritorio remoto ni ejecución arbitraria de comandos desde el servidor.

## Impresión y confirmaciones

PDF, PNG y JPEG, hasta 25 MB. Imágenes hasta 25 megapíxeles; 1 a 20 copias. En Android: ajustar al papel o tamaño real, papel del controlador/A4/Carta y color/monocromo. El envío inicial desde PC usa ajuste al papel y el papel del controlador.

Para tickets o etiquetas configura el rollo/tamaño en el controlador de Windows y genera un PDF de las medidas correctas. No incluye corte de papel, cajón de dinero, ESC/POS directo ni formatos propietarios. Word/Excel deben exportarse a PDF.

**Enviado a Windows** confirma entrega al controlador, no salida física de papel. **Sin confirmar** o **Resultado incierto** exige revisar la cola antes de volver a imprimir. Los reintentos de la APK y del EXE conservan el identificador y el archivo pendiente para no crear otro trabajo si se perdió la respuesta del servidor. No garantiza entrega física exactamente una vez ante fallos del controlador o del hardware.

## Personalización y actualizaciones

Desde **Logo / icono / contraseña** puedes cambiar/restaurar logo e icono de Windows y cambiar contraseña. PNG/JPG/WebP hasta 2 MB; el icono también admite ICO. El icono personalizado se aplica al panel, bandeja y accesos directos existentes; el del instalador/EXE en Explorador y el de Android son los incorporados en la compilación.

Cierra la versión anterior con **Salir** antes de actualizar el EXE. Datos Windows: `%LOCALAPPDATA%\JADPrint`. Se conserva esa ruta para mantener cuentas, colas, permisos y vinculaciones de versiones anteriores. Los códigos antiguos simples siguen siendo compatibles en los clientes que ya conservan una dirección; para nuevas instalaciones genera códigos PT3 con el servidor 0.6.0.

## Alojamiento opcional del servidor

Las PCs y móviles solo necesitan sus instaladores. Si se elige un alojamiento Python administrado, el código incluye `pc/central_server.py`, `requirements-server.txt` y una plantilla opcional `render.yaml`. Esa plantilla utiliza almacenamiento persistente y puede generar cargos; no se ha aplicado ni contratado un servicio.

En un alojamiento Python configura:

- `PRINTER_TAB_DATA`: ruta persistente de la base de datos y la cola.
- `PRINTER_TAB_ADMIN_EMAIL` y `PRINTER_TAB_ADMIN_PASSWORD` (o `PRINTER_TAB_ADMIN_PASSWORD_FILE`): solo crean la cuenta en la primera instalación; no cambian una cuenta existente. Guarda la contraseña como secreto del alojamiento.
- `PORT`: puerto interno del servicio, predeterminado 8765.
- `PRINTER_TAB_PUBLIC_URL`: dirección pública HTTPS, cuando no la proporcione automáticamente el alojamiento. Render entrega `RENDER_EXTERNAL_URL`, que se utiliza para los códigos si no hay una dirección guardada en la consola.

La entrada de inicio es `python pc/central_server.py`. Usa almacenamiento persistente: las bases de datos y archivos de la cola no deben perderse al reiniciar/publicar. La versión administra una cuenta por servidor y no implementa verificación ni recuperación por correo. La impresión por Internet y las rutas VPN reales deben probarse en el despliegue elegido.

## Desarrollo y pruebas

Servidor/agente en `pc/`; Android nativo en `android/`; panel Windows en `tools/Launcher.cs`. `tools/build.ps1` genera ambos instaladores; `-WindowsOnly` omite recompilar Android. Runtime incluido: Python 3.13.9, Pillow 12.0.0 y openpyxl 3.1.5. Compilación Android con JDK 21 y SDK 35; Windows con .NET Framework e Inno Setup 6. Las rutas pueden ajustarse en el script.

Pruebas: `python -m unittest discover -s tests -v` con las dependencias de `requirements-dev.txt`. La prueba JVM del mismo código de conexión Android se ejecuta con `tools/test_android_routing.ps1` y verifica cambio de ruta, reintento del mismo documento, identidad estable y rechazo de otro servidor. Usan servidores temporales y no imprimen en equipos reales; la prueba JVM no sustituye validar el spooler y las VPN en un móvil real. Clave Android fuera del repositorio: `%LOCALAPPDATA%\JADPrint\signing`; consérvala para futuras actualizaciones. No se publican claves, contraseñas, inventarios reales ni datos de cuentas.

## Diagnóstico cuando el panel Windows no abre

Descarga **PRINTER-TAB-Diagnostico-Windows-v2.zip** de Releases, extrae todos sus archivos y abre **Diagnostico-PRINTER-TAB.cmd** en el usuario afectado, sin elevar a administrador. Comprueba archivos de instalación, .NET, el runtime Python y eventos de arranque; intenta abrir el panel sin iniciar impresión. Abre un reporte local en Bloc de notas y no lo envía automáticamente. No lee cuentas, códigos o documentos ni restablece datos. El reporte incluye rutas locales y mensajes de Windows: revísalo antes de compartirlo con soporte. La herramienta ayuda a identificar la causa; no implica que un fallo concreto ya esté corregido.

El diagnóstico v2 mantiene siempre abierta su ventana y guarda también Inicio.txt con la salida de PowerShell, aunque no pueda generar el reporte completo. Si falta el PS1 muestra que debes extraer todo el ZIP.

Si PowerShell falla al cargar System.Management.Automation, usa **PRINTER-TAB-Diagnostico-Sin-PowerShell-v3.zip**: extrae todo y abre **Diagnostico-Sin-PowerShell.cmd**. Usa el runtime Python incluido y wevtutil, sin PowerShell. Si Python tampoco puede abrir, guarda Inicio.txt; de lo contrario abre Reporte.txt. No realiza reparaciones automáticas.

## Arranque Windows 0.6.2

El panel se compila explícitamente para x64 y ya no referencia System.Web.Extensions: la biblioteca JSON se incluye junto al EXE. El arranque captura excepciones de carga y creación de la ventana, muestra un aviso nativo y guarda el detalle en `%LOCALAPPDATA%\JADPrint\diagnostics`. Esto evita el cierre silencioso cuando la excepción puede capturarse; no repara bibliotecas de Windows dañadas ni garantiza resolver toda BadImageFormatException. Actualiza encima de la versión existente, sin restablecer los datos. La validación en el equipo Windows 10 20H2 afectado está pendiente.

## Usuario responsable / asignado

En la consola web, abre la tarjeta de un equipo en Computadoras o Asignar impresoras a PCs y móviles. Junto a Sucursal y ÁREA aparece **Usuario responsable / asignado**: escribe el nombre (hasta 120 caracteres) y pulsa **Guardar datos del equipo**. También puedes editarlo desde Inventario. Dejarlo vacío elimina la asignación manual del nombre. No crea una cuenta de acceso ni cambia los permisos de impresión.

El inventario y las dos hojas del Excel incluyen este campo. Se conserva en el servidor tras nuevas auditorías, cambios de sucursal por grupo, actualizaciones y respaldos/restauraciones. Los equipos existentes empiezan con el campo vacío. Para habilitarlo actualiza el servidor a 0.6.3 y recarga la consola; los clientes no necesitan registrarse nuevamente.

## Compilar Windows de 32 bits

Ejecuta `python tools/prepare_x86.py` y después `powershell -NoProfile -ExecutionPolicy Bypass -File tools/build.ps1 -WindowsOnly -Architecture x86`. La preparación descarga componentes oficiales con versiones fijadas y verifica los hashes de PyPI y las cabeceras PE x86; la procedencia y SHA-256 quedan en tools/x86-components.json. No mezcles archivos de package y package-x86. El instalador x86 utiliza el mismo perfil de datos y AppId para conservar cuenta y vinculación. La impresión física y la instalación de colas IPP dependen del controlador y de las interfaces disponibles en el Windows destino.

## Edición experimental para Windows XP SP3 x86

**PRINTER-TAB-Instalador-0.6.3-XP-x86.exe** es un cliente nativo separado del EXE moderno: no necesita Python, .NET ni PowerShell en XP. Se instala por usuario, crea acceso directo con icono y tiene desinstalador. El servidor central y la consola de administración permanecen en un sistema moderno.

Permite registro con correo y código PT3 de PC, publicar impresoras instaladas, recibir trabajos PDF y enviar un PDF a impresoras autorizadas de otras PCs. Usa HTTP por una LAN o VPN ya accesible; no instala VPN ni afirma compatibilidad de ZeroTier/Radmin actuales con XP. No ofrece HTTPS moderno, servidor local XP ni impresoras virtuales IPP en el menú de Word/Chrome. Es compatible con el protocolo y permisos del servidor actual. Auditoría XP básica (sistema, RAM y procesadores); los demás componentes se identifican como pendientes de revisión manual.

El motor incluido es SumatraPDF 3.1.2, última versión oficial para XP; solo se admiten PDF de hasta 25 MB. Se conserva el UUID de envíos pendientes y el estado incierto antes de imprimir; no se reimprime automáticamente después de un fallo. Credenciales cifradas con DPAPI en `%LOCALAPPDATA%\JADPrintXP` del usuario. La desinstalación conserva este perfil. Para un inicio limpio con otro servidor, primero revisa trabajos pendientes y, con la ventana cerrada, **renombra** esa carpeta como respaldo antes de vincular nuevamente; el registro e historial del servidor se gestionan desde la consola.

Código en `xp/`. Compilación: `python tools/prepare_xp.py` seguido de `powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_xp.ps1`. Procedencia y hashes de herramientas en tools/xp-components.json; herramientas solo para compilar. Prueba de protocolo aislada (sin impresiones físicas): `python tools/test_xp.py`. Se comprobaron cabeceras PE x86 y versiones de subsistema compatibles, identidad del servidor, DPAPI, UUID, persistencia y envío a la cola. No se ha completado la validación visual ni una prueba en Windows XP real. La prueba en el equipo XP y sus controladores físicos está pendiente.

### Correccion XP2 de conexion y texto

La edicion `PRINTER-TAB-Instalador-0.6.3-XP2-x86.exe` corrige acentos con cadenas C independientes de la codificacion del compilador, muestra las rutas y etapas que fallan y agrega **Probar conexion** sin consumir el codigo. **Ruta adicional LAN/VPN** prioriza una direccion HTTP del mismo servidor durante el registro; **Guardar ruta verificada** permite conservarla en una PC ya vinculada tras verificar la identidad. No modifica permisos ni garantiza conectividad si no hay ruta al servidor; Windows 12002 significa tiempo agotado.

## Edición experimental para Windows 7 (32 y 64 bits)

Descarga **PRINTER-TAB-Instalador-0.6.3-Windows7-x86.exe** de Releases. Es un cliente nativo x86 para ambas arquitecturas, con ventana, icono, acceso directo y desinstalador por usuario. Windows 7 SP1 recomendado. No requiere instalar Python, .NET ni PowerShell en el destino. El servidor y la consola permanecen en un equipo moderno.

Permite vincularse con correo y código nuevo PT3 de PC, publicar impresoras instaladas, recibir PDF y enviar PDF de hasta 25 MB a destinos autorizados. Incluye Probar conexión sin consumir el código y cambio de ruta verificada por identidad del servidor. Requiere HTTP por LAN o una VPN ya operativa; no instala VPN ni ofrece HTTPS moderno. No agrega impresoras virtuales IPP al menú Imprimir de Word/Chrome en Windows 7. Auditoría básica: sistema, RAM y número de procesadores. Sucursal, área y usuario responsable se editan desde la consola central.

Incluye SumatraPDF 3.6.1 x86 sin modificaciones. Guarda credenciales con DPAPI en `%LOCALAPPDATA%\JADPrintWin7`, independiente de XP y del cliente moderno; la desinstalación conserva este perfil. Conserva el identificador al reintentar envíos y el estado incierto antes de entregar trabajos al controlador. Revisa la cola antes de reenviar un trabajo incierto.

Código compartido en `xp/client.c` con `PT_WIN7`; instalador y guía en `windows7/`. Para compilar: `python tools/prepare_xp.py`, `python tools/prepare_windows7.py` y `powershell -NoProfile -ExecutionPolicy Bypass -File tools/build_xp.ps1 -Target Windows7`. Procedencia y hashes del motor en tools/windows7-components.json. Prueba aislada: `python tools/test_xp.py --windows7`. Se verifican protocolo, identidad, rutas, DPAPI, reintentos y cabeceras PE x86. **Pendiente validar instalación, interfaz y controladores en Windows 7 real**; las pruebas automatizadas no imprimen físicamente.

## Inventario XP y Windows 7: actualización 0.6.4

Instala **PRINTER-TAB-Instalador-0.6.4-XP-x86.exe** o **PRINTER-TAB-Instalador-0.6.4-Windows7-x86.exe** según el equipo, cerrando antes la ventana anterior. Conservan el perfil de su misma edición: no restablezcas ni generes otra vinculación si ya estaba registrada. Esta revisión sustituye el inventario básico descrito en las secciones históricas anteriores. El servidor moderno existente no necesita actualización.

Con la ventana abierta y la PC vinculada, el cliente envía inventario al arrancar y atiende **Solicitar auditoría** desde la consola, incluso con la recepción de impresión detenida. **Enviar inventario** permite solicitarlo desde el propio cliente. El registro muestra recopilación, entrega confirmada o fallo. Los fallos de envío inicial/manual se reintentan cada minuto mientras la ventana siga abierta; las solicitudes de consola permanecen pendientes hasta que el servidor confirma recepción. Cerrar la ventana detiene estas tareas.

Consulta local y de solo lectura mediante WMIC y el registro, sin PowerShell, Python ni .NET: fabricante/modelo, sistema, CPU, RAM total y módulos (capacidad, tipo DDR si lo informa MemoryType, velocidad y serie), BIOS/serie/Service Tag Dell, Asset Tag y UUID del producto, discos/modelo/capacidad/conexión, antivirus registrado en Seguridad de Windows y nombre/versión de Office publicados en el registro de programas o Click-to-Run. No ejecuta Win32_Product, Office ni consultas de claves/licencias. Cada consulta WMIC tiene un límite de ocho segundos; la recopilación completa puede tardar alrededor de 90 segundos. Si WMIC no está presente o WMI/registro deniega acceso, se envía lo obtenido junto con los motivos y datos básicos de las APIs de Windows.

Estos Windows no confirman siempre SSD/HDD ni el formato M.2. Solo se indica SSD o M.2 si figura expresamente en el modelo; no se deduce del bus SCSI/SATA/NVMe ni se presenta un dato desconocido como ausencia. La detección de antivirus registrado no certifica protección activa. Office muestra los nombres/IDs y versiones reportados por el registro; no se deduce la edición del número interno 16.0.

Se probaron ambas compilaciones con datos sintéticos: dos módulos RAM, dos discos, serie/Service Tag, Office y antivirus, ausencia de fuentes, decodificación UTF-16, entrega autenticada, reintento tras rechazo y cierre de solicitud de consola. Se validaron las hojas Equipos y Componentes del Excel del servidor. No se consultó hardware de usuarios ni se imprimió en equipos reales durante estas pruebas. Pendiente verificar la recopilación real y la interfaz en XP/Windows 7 destino.

## Inventario de TI — consola 0.7.0

Accede a **Inventario de TI** desde la cabecera de la consola o abre `/ti` en el mismo servidor. Utiliza la sesión administradora existente. Es un módulo patrimonial independiente de Auditoría de equipos: no modifica dispositivos registrados, trabajos de impresión, permisos ni inventarios enviados por agentes. No incorpora automáticamente auditorías como activos; el alta patrimonial es explícita.

### Uso

1. En **Catálogos**, registra marcas, modelos y proveedores. Cada modelo pertenece a una marca y puede incluir especificaciones que se proponen al dar de alta el equipo. Se incluyen las 12 categorías y los 122 tipos solicitados, más las sucursales EJIDOS, SAN PABLO, EJE8 y CUAUTITLAN. Puedes agregar categorías, tipos, marcas, modelos, proveedores y sucursales.
2. En **Alta de equipos**, selecciona categoría/tipo, clasificación (activo inventariable, accesorio o consumible), marca/modelo, conexión y estado. Captura especificaciones, compra, costo **por unidad en MXN**, garantía, ubicación, área y responsable. Agrega hasta 100 filas para registrar varias unidades del mismo modelo, con serie e ID independientes. Deja la serie vacía si el artículo no dispone de ella; evita textos como N/A o Sin serie.
3. El servidor genera un **SKU único por unidad** `TI-CATEGORIA-SUBCATEGORIA-0001`; por ejemplo `TI-IMP-TIC-0001`. Las claves son de tres letras A–Z. Cada tipo tiene una secuencia transaccional de 0001 a 9999; el consecutivo se asigna al guardar, nunca desde el navegador. Si el ID patrimonial está vacío se genera `PAT-000001`. La serie y el ID se comparan normalizados, sin diferencias de mayúsculas, espacios o signos. Si una fila del lote está duplicada, se revierte todo el lote sin consumir la secuencia. El SKU, la categoría y el tipo permanecen fijos tras el alta.
4. En **Inventario general**, busca por SKU, ID, serie, descripción, marca/modelo, responsable, área o ubicación. Filtra por categoría, marca, sucursal, estado, responsable y clasificación. La lista se pagina de 50 en 50. Selecciona filas para imprimir etiquetas patrimoniales en el navegador; no envía automáticamente trabajos a impresoras.
5. En **Ver / gestionar**, edita datos con motivo obligatorio, asigna un responsable, transfiere a otra sucursal o da de baja. Se conservan fecha UTC, administrador y valores antes/después. Las bajas no se borran ni admiten nuevos cambios. Los formularios detectan versiones desactualizadas y evitan sobrescribir cambios de otra sesión.
6. En **Registrar mantenimiento**, documenta servicios preventivos/correctivos, fecha, técnico/proveedor, costo y próxima revisión. Los servicios quedan en un historial permanente. La próxima revisión mostrada corresponde al último servicio por fecha, no al más recientemente capturado si se está agregando un servicio histórico.
7. **Reportes** agrupa unidades y costos de adquisición por sucursal, categoría, marca y estado (incluyendo operativos, reparación y bajas). Aplica los filtros del listado. **Exportar Excel** descarga Inventario TI, Mantenimientos, Movimientos y Reportes, con los mismos filtros. Los costos de servicios se mantienen separados de adquisición. Límite por archivo: 50,000 artículos y 200,000 registros de cada historial; reduce filtros si se excede. Los textos de Excel se guardan como texto, incluidas cadenas que comiencen por `=`.

### Integración y actualización

Actualiza **solo el servidor moderno** con el instalador 0.7.0 de su arquitectura, cerrando antes PRINTER-TAB. Se conserva la misma carpeta y AppId de instalación. No restablezcas los datos. Los clientes modernos, APK y las ediciones XP/Windows 7 siguen utilizando su protocolo existente y no necesitan actualizarse para este módulo de consola. El módulo no convierte XP/Windows 7 en servidores.

Datos en la misma base `hub.sqlite3`, con tablas independientes `ti_*`, índices y restricciones de unicidad. La migración es aditiva e idempotente. El respaldo/restauración completo existente incluye catálogos, activos, mantenimientos y movimientos porque conserva la base completa. Antes de actualizar un servidor en uso, descarga su respaldo desde la consola.

Archivos: `pc/ti_catalog.py` (catálogo inicial), `pc/ti_inventory.py` (validación, transacciones e informes), `pc/ti_routes.py` (API), `pc/ti.html`, `pc/ti.js`, `pc/ti.css`. Integración mínima en `hub.py` y enlace en la consola. Todas las rutas `/api/admin/ti/` exigen sesión administradora; no se admite acceso con tokens de PCs o móviles. La página usa las políticas de contenido y cabeceras existentes, construye texto con APIs DOM y no ejecuta HTML capturado.

Pruebas: `python -m unittest discover -s tests -p test_ti_inventory.py -v`. Navegador opcional con Node y Playwright disponibles: `python tools/test_ti_ui.py` (Chrome headless, perfil y servidor temporales, solo datos sintéticos; no imprime físicamente). Verifica el flujo de catálogo/modelo, alta múltiple, etiquetas simuladas, edición, asignación, transferencia, mantenimiento, baja, Excel filtrado, consola original y diseño móvil.

## Actualización 0.7.1 — copia editable de auditorías y etiquetas QR

**Auditorías, Excel y respaldo** ahora están en Inventario de TI. La consola de impresión conserva un enlace al complemento. Al actualizar, las auditorías existentes se copian automáticamente; cada reporte nuevo también genera o actualiza su copia patrimonial. Se vinculan por equipo y, si existe una serie válida ya registrada, con el activo existente para evitar duplicados. El reporte técnico original se conserva separado y se puede consultar dentro de la ficha del activo.

Esta revisión sustituye la regla 0.7.0 de alta exclusivamente manual. Los campos importados se actualizan solo mientras coincidan con su último valor automático: las correcciones manuales de responsable, área, ubicación, serie, marca/modelo o especificaciones se conservan. Compra, costo, garantía y estado no se sobrescriben por la auditoría. Si un dato nuevo no está disponible se mantiene el valor anterior cuando corresponde. Las copias fallidas conservan el reporte original y muestran un diagnóstico para revisión; Actualizar inventario reintenta estas copias. Las bajas no se reactivan por una auditoría. Eliminar el dispositivo registrado no elimina su copia patrimonial ni sus etiquetas.

La clasificación inicial requiere revisar tipo/categoría: la auditoría no siempre identifica si un Windows es escritorio, laptop o servidor, o si un Android es teléfono o tablet. Ahora puedes corregir categoría y tipo al editar: se genera el SKU correspondiente al nuevo tipo y el anterior queda reservado como alias de búsqueda. El ID interno del activo y la ruta de su QR permanecen estables. Esta regla sustituye la categoría/tipo inmutables descritos para 0.7.0.

### QR de solo información, sin APK ni sesión

Selecciona activos y abre **Etiquetas QR · dirección y tamaño**. Configura y guarda la dirección LAN/VPN del servidor. El QR abre `/q/<identificador aleatorio>` en el navegador, sin entrar a la aplicación, sin iniciar sesión y sin acceder a la consola. Su ficha muestra tipo, SKU, ID patrimonial, responsable, estado y fecha de actualización con los datos vigentes. No expone series, costos, compras, reportes completos, credenciales ni opciones de edición. El identificador QR es aleatorio y estable; conocer ese enlace permite consultar únicamente esa ficha. La corrección manual del responsable o del tipo aparece al volver a escanear sin reimprimir el QR si la dirección del servidor se conserva.

**Red:** una etiqueta contiene una sola URL. Para utilizar la misma por LAN y VPN, esa URL debe llegar al mismo servidor desde ambas rutas. No requiere dominio: puede ser una IP LAN con ruta anunciada por la VPN o la dirección VPN si todos los lectores pueden alcanzarla. Dos IP diferentes no permiten que el QR cambie de ruta por sí solo. La cámara abre el navegador; el servidor debe estar encendido y la VPN conectada cuando corresponda. No se modifica el firewall ni se crea una VPN. Cambiar la IP/dirección impresa requiere conservar su enrutamiento o reimprimir las etiquetas; los respaldos conservan los identificadores. Restaurar en otro servidor limpia la dirección QR guardada para que el administrador configure la correcta.

### Tamaños de etiqueta

- **25 × 15 mm**, QR de 13 mm: opción compacta para mouse/periféricos, recomendada a **300 dpi**. Imprime QR e ID; la ficha al escanear contiene los datos completos.
- **30 × 20 mm**, QR de 18 mm: alternativa compacta para **203 dpi** y superficies que permitan ese tamaño.
- **50 × 25 mm**, QR de 21 mm: para PCs, impresoras, monitores y otros activos; imprime además tipo, SKU, responsable y fecha.

Son puntos de partida, no garantías universales. Se conserva margen blanco de cuatro módulos por lado y corrección M. La interfaz verifica al menos tres puntos de impresora por módulo según resolución elegida; una URL larga puede requerir un tamaño mayor. Selecciona Hoja A4 o Rollo/una etiqueta por página. Imprime al 100 % sin ajustar ni encabezados/pies. Prueba lectura real con el móvil, material y controlador elegidos antes del etiquetado completo. En mouse usa una superficie plana sin cubrir sensor, patines ni compartimento de baterías.

Dependencia del servidor: qrcode 8.2, incluida en los instaladores modernos, con licencia y hashes en tools/qr-components.json. No cambia la APK ni los clientes legacy. Solo actualiza el servidor a 0.7.1. Para compilar, build.ps1 prepara esta dependencia en ambos runtimes; para despliegue Python instala requirements-server.txt. El decodificador jsQR de pruebas es exclusivamente de desarrollo, no se distribuye con la aplicación.

Pruebas adicionales: `python -m unittest discover -s tests -p test_ti_audits_qr.py -v`; `python tools/test_ti_ui.py` comprueba la decodificación independiente del SVG QR renderizado y abre la ficha con un navegador sin sesión. No se imprimen etiquetas físicas ni se prueban rutas de usuarios durante estas validaciones.

## Actualización 0.7.2 — descripción y sucursal en etiquetas y ficha QR

La ficha QR muestra la descripción como título y la sucursal en lugar del ID patrimonial y el responsable. Conserva tipo, SKU, estado y fecha de actualización. El ID patrimonial y el responsable permanecen en el inventario administrativo, pero no se muestran en esta ficha pública.

Las etiquetas impresas usan descripción y sucursal. En formato compacto la descripción se resume a 28 caracteres y en el general a 60 para mantener el tamaño elegido; la ficha QR muestra siempre el texto completo. Sin datos se muestra Sin descripción / Sin sucursal. Los enlaces QR ya impresos siguen siendo válidos y muestran el diseño nuevo al actualizar solo el servidor, sin restablecer datos ni generar códigos nuevos.

## Actualización 0.7.3 — selección de etiquetas y responsable en ficha web

En Inventario general puedes usar **Seleccionar todas del filtro** (incluye todas sus páginas y aplica los filtros capturados), **Seleccionar todo el inventario** (incluye artículos fuera del filtro), la casilla del encabezado para seleccionar/quitar la página actual y **Limpiar selección**. El contador indica cuántas unidades están seleccionadas y el alcance. La selección se conserva al cambiar de página; aplicar/limpiar filtros, actualizar el listado o guardar cambios la reinicia. El botón de etiquetas permanece deshabilitado mientras no hay unidades seleccionadas.

Las etiquetas se preparan en bloques de 50 peticiones, conservando una sola impresión final con todas las unidades elegidas y mostrando progreso. Se admiten selecciones de hasta 50,000 artículos, igual que el límite del listado exportable; para un volumen mayor se requieren filtros. Si los filtros o la selección cambian durante la preparación, se detiene para evitar imprimir un conjunto diferente del solicitado.

La **etiqueta impresa** sigue mostrando descripción y sucursal. La **ficha web al escanear**, sin sesión ni acceso a la consola, muestra también **Usuario responsable**, además de descripción, tipo, SKU, sucursal, estado y actualización. Si no hay nombre asignado muestra Sin asignar. El ID patrimonial sigue oculto en la ficha pública. Esta revisión sustituye únicamente la exclusión del responsable de la versión 0.7.2.

Solo se actualiza el servidor a 0.7.3, instalando encima sin restablecer datos. Los QR existentes conservan su enlace. La APK y los clientes XP/Windows 7 no requieren cambio por esta función.

## Actualización 0.8.0 — alta rápida de marca/modelo y bordes de corte

En Alta de equipos, usa **+ Agregar marca** junto al desplegable de marca o **+ Agregar modelo** junto al modelo. Se abre un formulario breve sin salir del alta ni perder descripción, especificaciones, unidades, costo u otros campos capturados. Guardar y seleccionar agrega el registro al catálogo y lo elige en el formulario. Un modelo requiere seleccionar antes una marca; su formulario muestra la marca de destino y permite capturar especificaciones. Si las especificaciones del activo estaban vacías se proponen las del modelo; el texto ya capturado se conserva.

Un nombre ya existente se selecciona sin crear otra entrada. La validación del servidor sigue evitando duplicados y modelos asociados a otra marca. Cancelar cierra el formulario breve sin modificar la captura; los errores se muestran dentro de esa ventana.

Todas las etiquetas llevan un **borde negro de 0.2 mm** como guía de corte, tanto en A4 como en rollo. El borde está incluido en las dimensiones elegidas; el espacio interior conserva el QR y su margen blanco. Los tamaños 25×15, 30×20 y 50×25 mm permanecen iguales. La etiqueta conserva descripción/sucursal y la ficha QR conserva responsable y demás datos, sin inicio de sesión.

Estas mejoras de formulario y etiquetas solo requieren actualizar el servidor. Para el nuevo colector de periféricos y homologación también se actualizan los clientes, como se indica a continuación.

## Inventario y asignación simplificada · 0.8.0

La consola abre **Compartir impresoras · 3 pasos**: elige la PC origen, marca sus impresoras y marca PCs/tablets/celulares receptores; pulsa **Compartir y autorizar**. Puedes buscar receptores por nombre o sucursal. Una sola operación habilita las impresoras elegidas y agrega sus permisos, conservando los anteriores. La sección **Asignación avanzada por equipo** conserva todas las opciones individuales. El agente de origen debe estar activo; las PCs modernas necesitan sus colas PRINTER-TAB instaladas y Android su servicio de impresión activado. Los clientes XP/7 conservan envío de PDF desde su cliente, sin colas universales en Word/Chrome.

En **Inventario de TI → Usuarios y perfiles**, el administrador principal crea usuarios Auditor (consulta y Excel) y Sistemas (gestión de inventario e impresión sin eliminar, desactivar ni dar de baja). Las restricciones se aplican también en la API. Usuarios, contraseñas, configuración y respaldo completo quedan reservados al administrador. Cambiar perfil/contraseña o desactivar un usuario revoca sus sesiones.

El campo **Nombre del equipo** sustituye visualmente a Descripción y aparece primero en el listado; también admite búsqueda. Se agrega **En stock por asignarse**. Las ediciones normales guardan historial automáticamente sin pedir motivo; bajas y movimientos siguen exigiéndolo. CPU, tipo RAM, tipo/conexión del disco, sistema/versión, antivirus, Office/versión, RAM GB y almacenamiento GB tienen campos y columnas independientes. La migración extrae datos de las especificaciones anteriores conservando las notas y las correcciones manuales. Excel excluye proveedor, costo y garantías, incluidos los datos financieros en snapshots del historial; esos valores internos no se borran.

En **Importar inventario → Descargar plantilla Excel**, captura una unidad por fila en la hoja Importar, valida y confirma. Hay catálogos desplegables e instrucciones. Se aceptan hasta 2,000 unidades por archivo de 5 MB; serie e ID como texto, SKU generado por el servidor. La validación no guarda datos y muestra los catálogos nuevos propuestos; confirmar revalida el mismo archivo y guarda todo el lote o nada. No sobrescribe unidades existentes ni acepta series/IDs duplicados, fórmulas, macros o enlaces externos.

El colector 0.8.0 agrega monitores, mouse, teclados e impresoras, y en Windows moderno dispositivos de imagen. Copia automáticamente las observaciones al inventario como unidades editables; conserva correcciones manuales y no da de baja equipos desconectados. En monitores modernos intenta leer EDID/serie. En XP/7 usa WMI disponible; muchas series, fabricantes o conexiones no son informados por el controlador. Un identificador PnP, nombre de cola o puerto **no se presenta como número de serie**. Revisa datos físicos y posibles duplicados de impresoras compartidas entre varias PCs antes de etiquetar. No equivale a una auditoría física ni identifica periféricos apagados o no expuestos por Windows.

## Homologación y paquetes por sistema · 0.8.0

| Equipo destino | Paquete |
|---|---|
| Windows XP SP3, 32 bits | `PRINTER-TAB-Instalador-0.8.0-XP-x86.exe` · cliente nativo |
| Windows 7, 32/64 bits | `PRINTER-TAB-Instalador-0.8.0-Windows7-x86.exe` · cliente nativo de 32 bits; en x64 usa WOW64 |
| Windows 10, 32 bits (x86/x32) | `PRINTER-TAB-Instalador-0.8.0-x86.exe` |
| Windows 10/11 y Server 2016/2025, x64 | `PRINTER-TAB-Instalador-0.8.0.exe` |

Windows Server requiere **Experiencia de escritorio** para el panel gráfico; no se ha validado Server Core ni ARM64. Las compilaciones y protocolos se verifican aquí, pero falta la instalación física en cada versión destino; no se afirma haber probado esas máquinas. Python 3.13 no se utiliza en XP/7: conservan un cliente C sin Python, .NET ni PowerShell. LAN/ZeroTier/Radmin requieren una ruta accesible al servidor; el correo identifica la cuenta pero no reemplaza la conexión de red.

En Releases se incluye **PRINTER-TAB-Kit-Actualizacion-0.8.0.zip** con los cuatro instaladores y `Actualizar-PRINTER-TAB.cmd`. Extrae **todo**, cierra PRINTER-TAB y ejecuta el CMD: detecta la versión de Windows y la arquitectura y abre el instalador adecuado. No necesita PowerShell ni bajar archivos desde el equipo antiguo. Instala encima sin restablecer la cuenta; los datos se conservan en el perfil de la misma edición y usuario. No migres de edición cambiando sus carpetas a mano.

En **Inventario → Homologación de PCs**, el administrador puede programar una versión estable oficial para clientes modernos que ya tengan **0.8.0 o posterior**. La primera instalación de este mecanismo es manual. El cliente debe mantener panel y agente abiertos; muestra versión, arquitectura, sistema y estado. Cada cliente consulta por HTTPS el repositorio fijo `mariogonzalez-890918/PRINT_PC_APK`, elige su arquitectura y verifica tamaño/SHA256 de la publicación antes de instalar; el servidor no puede enviar URLs arbitrarias. No hay firma de código propia ni se instala una versión inferior. Requiere salida HTTPS a GitHub y está sujeto a sus límites de API; no es un mecanismo de instalación sin Internet.

Se difiere la instalación si hay envíos pendientes o trabajos en las colas PRINTER-TAB. El panel se cierra para instalar y se reinicia con el agente; la consola confirma la versión al recibir su heartbeat. Revisa errores en `JADPrint/updates/<id>/apply.log` y `setup.log` del perfil local. XP/7 y el servidor continúan actualizándose manualmente con el kit; no se les envía el paquete moderno. Sistemas puede consultar homologación; solo Administrador la programa. La APK 0.6.3 se conserva porque estas funciones son de consola y clientes Windows.

## Eliminar activos seleccionados · 0.8.1

En **Inventario general**, Administrador puede marcar uno o varios activos, usar **Seleccionar todas del filtro** o **Seleccionar todo el inventario**, y pulsar **Eliminar activos seleccionados**. No pide por qué ni motivo escrito; muestra únicamente una confirmación con cantidad y algunos SKUs. Cancelar conserva la selección. Auditor y Sistemas no pueden eliminar desde la interfaz ni desde la API.

La eliminación retira los activos, sus QR, alias SKU, movimientos e historial de mantenimiento. No es una baja y no se puede deshacer desde esa pantalla. Se conserva un registro técnico con SKU, fecha y administrador; los consecutivos no se reinician. Las PCs registradas, impresoras compartidas, permisos y auditorías originales permanecen. Si el activo provenía de detección automática, esa fuente queda excluida para que otra auditoría o reinicio no lo vuelva a crear. Un lote inválido se rechaza completo sin eliminar parcialmente.

Para esta función basta instalar **0.8.1 en el servidor**, encima y con el mismo usuario, y recargar la consola. Los clientes 0.8.0 y APK 0.6.3 siguen funcionando. Los cuatro instaladores y el kit 0.8.1 también se publican para mantener una versión uniforme si se desea.

## Autorizar nueva detección y actualizar PCs · 0.8.2

Administrador dispone de **Inventario general → Activos eliminados · Autorizar nueva detección**. La lista muestra las detecciones bloqueadas, su PC, nombre, SKU anterior cuando se conoce, fecha y administrador que eliminó. Busca por PC/nombre/SKU, revisa el registro y pulsa **Autorizar nueva detección**. Solo requiere confirmación; no pide motivo. Auditor y Sistemas no pueden consultar esta lista ni levantar el bloqueo, también por API.

Al autorizar se retira únicamente el bloqueo elegido y se intenta copiar el último reporte guardado. Si no hay reporte válido, queda autorizado para una próxima auditoría. No restaura historial ni QR eliminados; puede crear una ficha y SKU nuevos, respetando la prevención de series duplicadas. Las demás exclusiones siguen activas. Si la PC de origen también fue eliminada del inventario, debes autorizar primero la PC y después sus periféricos. Se registra automáticamente quién autorizó y cuándo. Los datos bloqueados de 0.8.1 se conservan al migrar; pueden no tener SKU anterior, y se recupera el nombre desde el reporte cuando está disponible. Para esos registros usa la búsqueda por PC. Los activos manuales eliminados sin fuente de auditoría se dan de alta manualmente; esta lista controla detecciones automáticas.

Sí se pueden enviar actualizaciones desde **Inventario de TI → Actualizar PCs**: marca las PCs, escribe una versión estable publicada y pulsa **Enviar actualización**. Revisa versión y cantidad en la confirmación. El panel y agente de los clientes deben estar abiertos y conectados al servidor por LAN/VPN/Internet, con salida HTTPS a GitHub para descargar/verificar el instalador de su arquitectura. Los trabajos pendientes difieren la instalación. La consola confirma la versión cuando el cliente vuelve a reportar; no basta con que el archivo se descargue.

Este mecanismo funciona en clientes Windows modernos con **0.8.0 o posterior**, también x86/x32 y x64 según su paquete. Equipos anteriores requieren primero instalación manual. XP, Windows 7 y el servidor continúan actualizándose manualmente con su instalador compatible. No envía actualizaciones a la APK ni a iPhone. El acceso a la consola y la autorización de detecciones se habilitan actualizando solo el servidor a **0.8.2** y recargando el navegador. La compatibilidad de instalaciones físicas y el despliegue remoto real siguen pendientes de comprobar en los equipos destino; las pruebas de protocolo se realizan con datos sintéticos.

## Consulta oficial y diagnóstico de actualizaciones · 0.8.3

En **Actualizar PCs**, escribe una versión estable publicada y pulsa **Comprobar versión desde el servidor**. La petición se realiza desde el servidor que ejecuta PRINTER-TAB, aunque el navegador esté en otra computadora. Comprueba disponibilidad de los paquetes modernos x86/x64; no prueba la conexión de las PCs clientes ni ejecuta instaladores. Los errores distinguen versión no pública/inexistente, límite de consultas, rechazo HTTP, proxy, certificado HTTPS, DNS y tiempo de espera.

Desde 0.8.3 se consulta primero `update-manifest-VERSION.json` desde el enlace fijo HTTPS de Releases del repositorio oficial. Evita depender de la cuota de la API de GitHub. Si ese archivo no está disponible, como en versiones anteriores, se intenta la API. Los metadatos válidos deben corresponder al repositorio, versión estable, nombres/URLs fijos, tamaño y SHA256. Una respuesta inválida no habilita instalar un archivo arbitrario; no se desactiva la validación TLS ni se agrega un token de GitHub a la aplicación. Cada cliente sigue verificando el binario antes de instalarlo. El JSON no tiene firma digital propia; su procedencia se verifica mediante HTTPS del repositorio fijo.

Si ninguna PC seleccionada necesita actualización o todas requieren instalación manual, la consola muestra esos motivos sin consultar Internet. Si hay candidatos, revalida su estado antes de programar para evitar duplicar tareas pendientes.

Instala **0.8.3 en el servidor** para la comprobación y los errores detallados. Los clientes 0.8.0–0.8.2 conservan su consulta anterior a la API; si esa API está bloqueada o agotada en su red, necesitarán acceso restablecido o instalación manual de 0.8.3 para usar el catálogo directo en futuras actualizaciones. Si se bloquea todo HTTPS hacia GitHub/CDN, la consulta alternativa tampoco sustituye esa conexión: configura Internet/proxy/certificados o usa el kit de instalación manual. No se afirma haber identificado la causa del error en un servidor remoto sin su diagnóstico. Se verificó la publicación 0.8.2 desde el entorno de desarrollo.

## Respaldo HTTPS nativo de Windows · 0.8.4

Si Python/OpenSSL rechaza el certificado de GitHub en Windows, los metadatos y descargas del actualizador intentan **WinHTTP**, usando la validación TLS de Windows y su configuración automática de proxy. No requiere PowerShell ni importar certificados desde la consola. **Comprobar versión desde el servidor** indica si la consulta exitosa usó `Python/OpenSSL` o `Windows/WinHTTP`.

Se mantienen validación de certificados/nombre de servidor por Windows, TLS 1.2/1.3, destinos HTTPS fijos, revisión manual de cada redirección, límites de lectura, tamaño oficial y SHA256 del binario. No se usa ninguna opción para ignorar certificados, no se modifica el almacén de confianza de Windows ni se desactiva el antivirus. No se envían credenciales Windows automáticamente. Si Windows también rechaza el certificado, la operación sigue bloqueada y debe revisarse la cadena de confianza o el proxy autorizado.

Instala **0.8.4 en el servidor** y recarga la consola. En Actualizar PCs escribe `0.8.4` y pulsa Comprobar versión desde el servidor. Los clientes modernos también necesitan 0.8.4 para disponer de este respaldo en su descarga; si su conexión anterior falla, instala esa primera actualización manualmente con el kit. XP/7 siguen utilizando su edición nativa manual. Se comprobó una consulta real WinHTTP desde el equipo de desarrollo; aún debe probarse en el servidor remoto que mostró el error.

## QR reutilizable, activación y etiqueta cuadrada · 0.9.0

La ficha del navegador muestra **SKU, Tipo de equipo, Marca, Modelo, Nombre del equipo, Sucursal, Área y Estado**, conservando responsable y día de actualización. Su lectura activa sigue sin requerir APK ni acceso a la consola. El ID patrimonial, serie y datos económicos no se publican.

La etiqueta distingue **Activo**, **Por activar** (sin equipo asignado), **Inactivo** (vinculado pero sin mostrar datos) y **Suspendido**. Dar de baja o eliminar un activo **conserva su QR** y lo suspende. Al eliminar, deja de apuntar al registro borrado; puede asignarse a otro activo. Al dar de baja, mantiene el vínculo para una eventual reactivación. La migración conserva los enlaces ya impresos y suspende los de equipos que ya estaban de baja.

Al escanear, abre **Gestionar QR con clave** y valida correo/contraseña de **Administrador o Sistemas**. Auditor no puede gestionar etiquetas. Es un acceso de 10 minutos limitado a ese QR; no abre una sesión de consola y se invalida si cambia la clave/perfil o se desactiva el usuario. La aplicación no guarda la clave en el QR. Puedes:

- Activar o inactivar la etiqueta vinculada y suspenderla para un uso posterior.
- Buscar un activo vigente por SKU/nombre/serie y **reasignar el mismo QR**.
- **Registrar un equipo nuevo** desde la ficha móvil: categoría/tipo, marca/modelo (existentes o nuevos), nombre, sucursal, área, responsable, serie y estado. SKU e ID patrimonial se generan automáticamente; registro y vinculación son una sola transacción, sin duplicar series.
- **Reactivar el equipo vinculado dado de baja y su QR**, confirmando el regreso del activo a Operativo. Se conserva su identidad e historial. Si el registro fue eliminado, se elige otro o se crea uno nuevo; no se recupera su historial borrado.

Cada acción comprueba de nuevo el perfil y la revisión de la etiqueta para evitar sobrescribir cambios concurrentes, y deja registro de actor/fecha. Todas las copias impresas de un mismo QR pasan a mostrar el equipo al que se reasigne. Las etiquetas eliminadas por versiones anteriores a 0.9.0 pueden registrarse nuevamente al escanear su enlace válido y autorizarlo; no se restauran por ello sus datos borrados. Las exclusiones de detección automática permanecen independientes y no se levantan al reutilizar una etiqueta.

En **Etiquetas QR · dirección y tamaño**, el formato predeterminado es **Solo QR: 25 × 25 mm (2.5 × 2.5 cm)**: borde negro de 0.2 mm, QR con margen blanco y sin texto, logo, SKU ni nombres impresos. Disponible para A4 o rollo, al 100 % de escala. Los formatos anteriores siguen disponibles. **Imprimir QR por activar · 25 × 25 mm** genera de 1 a 100 etiquetas sin asignar, sin seleccionar activos; posteriormente se activan desde el teléfono. El margen blanco debe conservarse. Se verificó el QR renderizado a 203 y 300 dpi, pero se debe comprobar la impresión física con el controlador, adhesivo y papel elegidos.

Para estas funciones basta **actualizar el servidor a 0.9.0**, con el mismo usuario e instalando encima sin restablecer datos, y recargar la consola. APK 0.6.3 y clientes actuales siguen funcionando. La dirección impresa del servidor debe seguir siendo accesible desde LAN/VPN: cambiar la IP no modifica el papel ni el enlace ya impreso.


## Excel editable, ID bajo el QR y aprobación de periféricos · 0.9.1

Actualiza el **servidor** instalando encima con el mismo usuario, sin restablecer datos, y recarga la consola. Los clientes existentes, incluidos XP/Windows 7 y APK 0.6.3, pueden seguir enviando sus reportes sin reinstalar para estas funciones.

- **Exportar Excel → editar → Importar Excel**: usa la hoja `Inventario TI` del mismo archivo. Se actualizan los equipos existentes por ID interno y versión; conserva las columnas ocultas y el SKU. Vista previa y confirmación del lote completo, hasta 2,000 filas y 5 MB; para inventarios mayores exporta por filtros. Si el equipo cambió desde la exportación, vuelve a exportar antes de editarlo. No se eliminan activos, no se cambian sus QR, costos ni garantías. Categoría/tipo se reclasifican desde Ver / gestionar; marcas/modelos/sucursales nuevos se agregan primero al catálogo. Los reportes, movimientos y mantenimientos son de consulta, no se importan. Para unidades nuevas sigue disponible **Descargar plantilla Excel**.
- **QR + ID patrimonial**, predeterminado de 25 × 25 mm: QR con margen blanco, ID debajo y borde negro para corte. Verificado mediante lectura independiente a 203 y 300 dpi. Las etiquetas por activar no tienen ID patrimonial hasta vincularse a un activo; reimprime entonces para mostrar su ID. Si reasignas una etiqueta a otro activo, reimprime para actualizar el texto físico.
- **Enviar inventario a equipos**, tanto en la consola principal como en Inventario → Auditorías y respaldo: solicita el reporte a equipos activos registrados; necesitan conexión al servidor y agente/APK abierto. No instala software ni garantiza información que el sistema operativo no reporte.
- **Revisar periféricos pendientes**: muestra PC, tipo, nombre, serie y estado. Selecciona y aprueba los que deseas incorporar; **No incorporar seleccionados** conserva la decisión en futuros reportes. Los activos ya vinculados se actualizan preservando correcciones manuales, sin volver a crearse. Los eliminados permanecen bloqueados hasta la autorización explícita del Administrador. Una vista previa que cambió requiere nueva revisión; el lote se confirma de manera atómica. Los periféricos sin serie o con datos genéricos requieren comprobación física antes de aprobarlos, especialmente si aparecen desde varias PCs.

Los perfiles se conservan: Administrador y Sistemas editan/importan y aprueban periféricos; Auditor únicamente consulta y exporta. Sistemas no puede eliminar ni dar de baja activos.


## Etiqueta de 3.5 × 3.5 cm · 0.9.2

El formato cuadrado predeterminado y los QR por activar ahora miden **35 × 35 mm** con borde negro. El ID patrimonial aparece debajo del QR; no se imprime SKU. En el formato General también se sustituye el SKU impreso por el ID patrimonial. La hoja A4 usa cinco columnas para respetar márgenes y tamaño físico; en rollo cada página mide 35 × 35 mm. Imprime al 100 %, sin ajustar. Los SKU internos y los enlaces QR existentes se conservan. Actualiza el servidor y recarga la consola; no requiere reinstalar los clientes para este cambio.


### Estado del equipo, perfiles y QR · 0.9.2

El estado del equipo admite **Activo** e **Inactivo**, además de los estados anteriores. Está disponible en Alta/Editar, filtros, plantilla de importación y columna Estado del Excel exportado editable. Ver / gestionar incluye botones para cambiarlo. Los inactivos no aparecen en el listado, detalle, reportes, selección ni Excel del perfil Auditor; tampoco se muestran en sus auditorías de equipos vinculados. La restricción se aplica en el servidor.

Al escanear el QR de un equipo Inactivo no se muestran sus datos. La activación requiere clave de **Administrador** o **Superadministrador**, con confirmación de reactivación. Sistemas y Auditor no pueden usar la credencial QR ni activar un equipo previamente Inactivo por consola o importación. El Superadministrador es la cuenta principal existente; desde Usuarios y perfiles puede crear Administradores delegados para gestionar inventario y activar por QR. Estos administradores no pueden administrar usuarios, eliminar, dar bajas, cambiar infraestructura ni restablecer el servidor: esas facultades siguen reservadas a la cuenta principal.

**Liberar QR para otra asignación** conserva el activo y desvincula sus etiquetas, que quedan Suspendidas sin mostrar datos anteriores. **Eliminar equipo y liberar QR** (cuenta principal) borra el activo y deja sus QR reutilizables con autorización. Siempre reimprime la etiqueta tras reasignarla para que el ID patrimonial físico corresponda al nuevo activo. La eliminación mantiene el bloqueo de detección automática anterior.


## Lotes de 500 y borde solo alrededor del QR · 0.9.3

Actualiza el servidor y recarga la consola. En Inventario general → Etiquetas QR · dirección y tamaño, el campo **Total de etiquetas del lote** propone **500**. Selecciona los equipos existentes que quieras incluir y pulsa **Imprimir lote: seleccionados + QR por activar**. Ejemplo: 80 seleccionados + 420 códigos nuevos = 500 etiquetas. Los QR existentes conservan su URL y estado; los nuevos quedan Inactivos/Por activar, sin equipo asignado, sin ID patrimonial todavía y sin crear activos vacíos ni aparecer en el inventario del Auditor. Para imprimir 500 todos por asignar, limpia la selección y usa el mismo lote. También puedes elegir 500 en QR por activar. La activación y asignación posterior mantienen la autorización de Administrador o Superadministrador.

El lote mide 35 × 35 mm por etiqueta. Se elimina el marco exterior de la etiqueta: ahora el borde negro rodea únicamente el QR, por fuera de su margen blanco de lectura. El ID patrimonial de los equipos asignados queda debajo y fuera del recuadro; no se imprime SKU. La misma corrección se aplica a los formatos anteriores. Imprime al 100 %, sin ajustar tamaño.

**Reimprimir etiquetas preparadas** vuelve a imprimir los mismos códigos que están en pantalla, sin generar otros, mientras la página siga abierta. Si cierras o recargas la página se pierde esta preparación; los QR ya creados siguen guardados y utilizables al escanearlos. Generar otro lote crea nuevos códigos por activar. El lote mixto se genera atómicamente: si falla un equipo seleccionado no se guardan QR parciales de esa solicitud.


## Direcciones conservadas, rutas nuevas y recuperación · 0.9.4

En Etiquetas QR puedes guardar LAN, Radmin y ZeroTier **solo para QR nuevos**. Las direcciones indicadas son LAN `http://192.178.0.220:8765`, Radmin `http://26.18.148.82:8765` y ZeroTier `http://10.82.173.226:8765`; confirma los campos y activa Rutas alternativas al guardar. Se prueba ese orden con hasta cinco segundos por ruta, verificando el token y la identidad del servidor antes de cambiar de dirección.

**Límite de red:** el navegador tiene que abrir primero la dirección contenida en el QR para cargar la lógica. Si esa IP no responde desde donde estás, no puede redirigir por sí sola; sin página puente accesible no se cubre ese primer fallo. HTTPS hacia HTTP y las políticas de acceso a redes privadas también pueden bloquear comprobaciones. La ficha muestra enlaces manuales a las rutas cuando logra cargar. No se activa ninguna VPN ni se crea conectividad entre redes.

Cada código nuevo guarda su dirección y sus rutas al generarse. Cambiar ajustes posteriores no cambia sus enlaces, token, estado o asignación, tampoco al reimprimir. Para códigos anteriores que aún no guardaban origen, se utiliza la dirección previa guardada; si falta, se exige indicar la dirección de los QR ya impresos antes de guardar o reimprimir. Si los lotes históricos se imprimieron con direcciones diferentes, no se puede deducir su origen solo por el token: conserva el papel y verifica la dirección histórica antes de reimprimir. Los QR antiguos no reciben el nuevo script de redirección.

**Recuperación de Windows moderno:** el instalador identifica la versión real mediante `pc/version.py` y rechaza reemplazar una versión más nueva por otra anterior. Antes de actualizar una instalación existente crea una copia verificada de los archivos del programa en la carpeta hermana `PRINTER-TAB-rollback`. Si no puede identificarla o respaldarla, cancela sin reemplazar el programa. Después de copiar valida importaciones del runtime; si falla o se interrumpe la instalación, intenta restaurar el respaldo anterior. Esto complementa la reversión del instalador. No se considera una prueba completa de funcionamiento de la impresora o interfaz.

El panel incluye **Versión anterior** y el menú Inicio incluye **Regresar a versión anterior** para cuando el panel nuevo no abra. Detén los servicios y confirma la recuperación; la copia se comprueba antes de restaurar. La cuenta, inventario y asignaciones en `JADPrint` no se borran ni se reemplazan. El programa recuperado vuelve a utilizar el comportamiento de esa versión. Se necesita un respaldo creado por este instalador; una instalación nueva sin versión previa no puede regresar. No reinicia Windows. La recuperación automática/manual descrita corresponde al instalador moderno x64/x86; XP y Windows 7 conservan su edición nativa y actualización manual.

Las pruebas utilizan carpetas de programa y cuentas sintéticas. No se instaló ni restauró esta PC, ni se modificaron impresoras o datos reales. Las pruebas de rutas simulan fallos y no certifican que la VPN real esté conectada.


### Importar respaldo desde la consola

En **Inventario → Auditorías y respaldo**, junto a Descargar respaldo, abre **Importar/restaurar respaldo del servidor**. Elige el ZIP de PRINTER-TAB (hasta 128 MB), valida y revisa la cuenta y cantidades; escribe RESTAURAR y confirma. Solo el Superadministrador puede hacerlo y el respaldo debe ser de la misma cuenta. Se conserva la contraseña actual y la dirección configurada de este servidor.

La restauración reemplaza el inventario por el respaldo; guarda antes una copia descargable del estado actual. El servidor entra en mantenimiento, espera a que terminen otras solicitudes y rechaza la restauración si hay impresiones pendientes o reclamadas. Se cierran las sesiones, se desactivan los equipos importados y se quitan sus permisos de impresión para volver a vincular y asignar explícitamente. Los trabajos pendientes del respaldo no se reimprimen.

Los códigos QR actuales se conservan con sus direcciones; si su activo ya no existe en el inventario restaurado, quedan suspendidos y sin asignar. Los QR que solo estaban en el respaldo se recuperan con sus datos originales. Después vuelve a iniciar sesión con la contraseña actual. El botón **Descargar respaldo previo a la última restauración** recupera la copia automática previa. Este ZIP restaura datos del servidor y es distinto de Versión anterior, que recupera archivos del programa.

Se refuerza además la lectura Unicode de LOCALAPPDATA y la recuperación conservadora de rutas con acentos mal codificados: solo se corrigen si coinciden con la carpeta que Windows identifica para el usuario actual. No se cambia una carpeta de datos existente por otra silenciosamente. Si hay una denegación real de permisos, no se evita ni se ejecuta como otro usuario. La vinculación comprueba que pueda guardar localmente antes de contactar al servidor.


## Rutas para QR existentes y selección manual · 0.9.5

En Etiquetas QR, **Habilitar rutas alternativas** y **Aplicar también a QR ya existentes** permiten que los códigos ya impresos usen la política de rutas al abrir su ficha, sin cambiar su URL, patrón, estado o asignación. La opción de existentes queda marcada de forma predeterminada; una configuración de rutas habilitada de 0.9.4 sin esa marca explícita también se aplica a los anteriores al actualizar.

Según lo solicitado, el orden de los QR existentes es **LAN → ZeroTier → Radmin**; para los generados después de guardar la configuración es **LAN → Radmin → ZeroTier**. Hay hasta cinco segundos por intento. Si LAN responde y confirma la identidad/token del servidor, se conserva: que siga apareciendo 192.178.0.220 no es un fallo en ese caso. Guardar otra configuración considera existentes a los códigos que ya se habían generado.

Los enlaces manuales llevan `?ruta=manual`: al elegir ZeroTier o Radmin se mantiene esa ruta y no se vuelve automáticamente a LAN. El enlace impreso no se modifica ni necesita reimpresión. Al desmarcar aplicar a existentes, los anteriores conservan la configuración que tenían al generarse. La primera dirección del papel tiene que cargar para ejecutar el script: sin página puente no se resuelve un primer enlace totalmente inaccesible. También siguen aplicando los bloqueos del navegador sobre HTTP/HTTPS o redes privadas.

Actualiza el servidor a 0.9.5, recarga la consola, verifica ambas marcas y guarda. Recarga la ficha del QR para que lea la versión nueva. Se mantienen la importación/restauración de respaldos y la recuperación de versión de 0.9.4.

La ficha abierta vuelve a comprobar la conexión cada cinco segundos mientras está visible, al recuperar conexión y al volver a la pestaña. Esto permite cambiar a VPN si LAN cae después de cargar. La elección manual desactiva ese cambio automático en esa visita. Sigue sin cubrir una primera URL inaccesible ni evitar los bloqueos de red del navegador.
