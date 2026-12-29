# PRINTER-TAB 1.1.2 · RealVNC existente y clave opcional configurable

Se corrige el caso de PCs con RealVNC existente. La detección es de solo lectura y no lee contraseñas: si encuentra RealVNC Server en una PC vinculada sin un registro nativo previo, registra sus direcciones y el proveedor automáticamente, sin pedir contraseña VNC ni instalar TightVNC encima. El servidor debe actualizarse primero.

Al conectar desde Windows se abre el RealVNC Viewer ya instalado, pasando solamente la dirección del equipo. El visor conserva su autenticación, credenciales guardadas y SSO si ya existen; PRINTER-TAB no solicita una contraseña de Windows ni afirma que ese acceso sea sin autenticación. Si la política real del servidor pide una credencial, el propio visor la solicitará. No se cambian las políticas de Windows, la autenticación del servidor ni las contraseñas de las cuentas locales.

En Opciones avanzadas → Vincular VNC existente, si se detecta RealVNC no aparece el campo de ocho caracteres. Para VNC clásico con contraseña propia, se permite una clave editable de 4 a 8 caracteres, con **1980 como valor inicial del formulario**, a petición de TI. Ese valor no se aplica a Windows, no reemplaza la contraseña del VNC existente y no cambia la clave de acceso al panel de TI. Debe coincidir con la contraseña ya configurada en el servidor clásico. Las preparaciones nuevas administradas siguen generando credenciales propias por dispositivo.

RealVNC no se redistribuye ni se reconfigura: debe estar instalado en el controlador para abrir su autenticación compatible. En Android, la APK 0.7.1 abre RealVNC Viewer cuando el destino es RealVNC y ofrece el enlace oficial de instalación si falta. Para servidores VNC clásicos y tablets con el componente incluido conserva el visor integrado. No se pasan credenciales en enlaces o argumentos de RealVNC.

Si ya hay un registro de otro proveedor, se conserva. Un administrador debe retirarlo desde Soporte técnico y vincular RealVNC; no se cambia un secreto conocido silenciosamente. Desactivar el acceso RealVNC desde PRINTER-TAB deshabilita el directorio del producto, pero no detiene ni modifica el servicio externo ni sus conexiones; se administran desde RealVNC.

Se conserva la corrección de empaquetado de la 1.1.1, la comprobación de los tres runtimes y el registro de diagnóstico del instalador.


Actualiza primero el servidor y después las PCs. Incluye servidor/visor TightVNC 2.8.91 para Windows y APK PRINTER-TAB 0.7.1 con visor propio basado en noVNC 1.7.0 y componente oficial droidVNC-NG 2.22.3 incluido para recibir soporte.

## PCs

1. Instala encima la edición servidor o cliente x64/x86 correcta; conserva la cuenta Windows y los datos.
2. En clientes vinculados, la actualización prepara VNC automáticamente. Autoriza Windows una vez si solicita administrador. No escribe contraseñas de Windows en PRINTER-TAB.
3. Abre Soporte técnico, entra con tu correo y la contraseña REMOTA ya configurada, y haz doble clic en un equipo preparado. La lista se actualiza cada 15 segundos y prueba rutas LAN/VPN simultáneamente.

El visor nativo está incluido: no depende de la marca del VNC Viewer que tengas instalado ni exige instalar otro visor manualmente. Un visor existente por sí solo no permite recibir soporte: el destino necesita un servidor. No se cambia una configuración TightVNC externa; puede vincularse desde Opciones avanzadas → Vincular servidor VNC existente en ESTA PC usando su contraseña existente de 4 a 8 caracteres y el puerto 5900. Si existe otro registro en la consola, un administrador debe retirarlo antes de cambiar su credencial.

Al migrar desde el componente anterior se conserva una copia cifrada de su configuración. No se desinstala ni altera RustDesk externo; los destinos anteriores siguen siendo compatibles. VNC nuevo usa 5900 y el componente anterior usa 21118. Las desactivaciones explícitas se conservan.

## Tablets y celulares Android

Instala PRINTER-TAB-Android-0.7.1.apk encima de la APK anterior; conserva la firma y la vinculación.

- **Dar soporte:** Soporte técnico → Conectar a un equipo → seleccionar. El visor VNC abre dentro de PRINTER-TAB; no necesitas instalar VNC Viewer en la tablet para controlar una PC u otra tablet preparada.
- **Recibir soporte:** Soporte técnico → Recibir soporte en esta tablet. Instala el componente incluido, ábrelo y autoriza Accesibilidad. Copia su Access key / clave de integración una vez, pégala en PRINTER-TAB y pulsa Iniciar y registrar. PRINTER-TAB genera y guarda cifrada la contraseña propia y registra sus direcciones automáticamente cuando el componente confirma el inicio. No necesitas escribir IP ni contraseña VNC.
- Android debe autorizar instalar el componente y compartir pantalla. Estos permisos y los indicadores visibles no se omiten. La autorización de pantalla puede solicitarse en cada inicio del componente según Android.
- Para suspenderlo usa Detener soporte de esta tablet o el control visible del componente. No se promete control antes de que Android conceda los permisos ni mientras el sistema haya detenido el componente.

La preparación de Android es guiada y requiere esa clave inicial de integración; no es una instalación completamente silenciosa. Se incluyen la APK compañera y su licencia, sin descargas adicionales para este paso.

## Actualizar PCs desde la consola y avisos en la APK

La actualización del cliente Windows se comprueba desde el panel cada 15 segundos, sin requerir Iniciar impresión. El panel debe permanecer abierto o en la bandeja. El agente de impresión que inicia este panel no ejecuta otra descarga en paralelo. Cada PC resuelve su paquete oficial por arquitectura, verifica HTTPS y SHA256, y comunica descarga, espera, instalación o error.

Después de descargar, el panel reevalúa las operaciones activas. Si hay impresión en curso no instala. Si su agente está activo, solicita una pausa y espera una confirmación del proceso correcto antes de cerrarlo; no mata al agente mientras imprime. Se conserva el retorno a la versión anterior. El instalador actualiza la misma carpeta de la aplicación, también si es una ruta personalizada; Windows puede solicitar autorización de administrador si esa carpeta la requiere. La consola confirma la actualización únicamente cuando el cliente reporta que está ejecutando la versión objetivo o una posterior. Un fallo del instalador se comunica con su código y referencia al diagnóstico, sin repetirse automáticamente.

**Primera instalación de este mecanismo:** las versiones anteriores no pueden incorporar este código si no están ejecutando su agente. Para pasar desde esas ediciones a 1.1.2, activa temporalmente Iniciar impresión para recibirla por el mecanismo anterior o instala el EXE/kit 1.1.2 una vez. Desde 1.1.2 no será necesario activar impresión para recibir futuras actualizaciones. Una aplicación cerrada y sin agente no puede recibir una orden de la consola. El servidor central utiliza su instalador completo durante una pausa y no se reemplaza por el paquete de cliente. Las ediciones XP/7 conservan su flujo legacy.

La APK **0.7.1** incluye el botón y aviso **Tienes una actualización · Descargar y actualizar**. Busca ediciones estables del repositorio oficial, comprueba tamaño/SHA256, nombre de paquete, versión y firma de Android antes de abrir la instalación del sistema. No envía el token de la cuenta a GitHub ni admite APK de otra firma. Conserva la oferta si pospones la instalación y no vuelve a descargarla al regresar del permiso de instalación si la copia sigue verificada. Android requiere confirmar la instalación; no se omite esa confirmación.

El aviso se consulta al abrir la APK, manualmente con Buscar actualización, y cuando el servidor anuncia una edición nueva durante la sincronización en primer plano. La versión 0.7.0 y anteriores necesitan primero instalar 0.7.1 manualmente para disponer del aviso. RealVNC existente sigue usando su visor compatible y la autenticación que tenga configurada.

## Red y seguridad

Usa una LAN de confianza o ZeroTier/Radmin conectados en ambos extremos. No abras 5900 a Internet. VNC clásico limita su credencial efectiva a 8 caracteres y no cifra la pantalla: la confidencialidad del trayecto depende de la VPN o de la red de confianza. Las credenciales son propias por equipo, nunca la contraseña universal de TI. No se incluye ninguna contraseña real dentro del instalador o de Git.

La contraseña de acceso a PRINTER-TAB y la contraseña REMOTA de TI se conservan separadas. El valor opcional 1980 del formulario VNC clásico no cambia estas cuentas. El servidor mantiene credenciales de dispositivos con DPAPI; el cliente Windows mantiene su estado con DPAPI CurrentUser. La instalación elevada recibe solamente una solicitud temporal protegida, nunca tokens de cuenta. El formato obfuscado del proveedor no sustituye el cifrado: los archivos temporales del visor tienen permisos explícitos y se eliminan cuando cierra.

La regla de Windows queda limitada a redes locales y rangos VPN. Se preservan la identidad del componente, sus controles visibles y la posibilidad de detener el soporte localmente. El administrador controla el directorio y sus permisos desde la consola.

## Apagado y archivos

Apagar y reiniciar se programan a **1 segundo después de que la PC recibe la orden**. La red y el procesamiento del agente pueden añadir demora antes de recibirla. La confirmación advierte de cambios sin guardar. No se repiten operaciones interrumpidas automáticamente.

Entre PCs, la ventana TightVNC ofrece archivos en su barra de herramientas. El visor integrado Android se centra en pantalla/teclado/puntero; la transferencia de archivos VNC con tablets no está integrada en esta edición. Se conserva el envío administrativo de archivos de PRINTER-TAB a PCs y el flujo anterior compatible donde corresponda.

## Compatibilidad y validación

Este instalador corresponde a Windows 10/11 y Server con runtime moderno x64/x86. Las ediciones XP/7 anteriores se conservan; no se afirma que esta edición funcione en ellas. Android requiere 8 o posterior y WebView actualizado.

Se prueban permisos, migración de esquema, separación de sesiones, conservación de credenciales, instalación simulada, recuperación y transporte con datos sintéticos. No se instala un servidor VNC ni se controla un escritorio real en la PC de desarrollo. UAC, fabricantes Android y rendimiento final deben verificarse en los destinos antes de desplegar a toda la flota.

La responsiva por equipo queda pendiente del machote proporcionado por TI; no se añadió un documento inventado.

Componentes y fuentes: [TightVNC](https://www.tightvnc.com/download/), [droidVNC-NG](https://github.com/bk138/droidVNC-NG/tree/v2.22.3), [noVNC](https://github.com/novnc/noVNC/tree/v1.7.0). Se conservan licencias e identidades originales. Las fuentes correspondientes se adjuntan en Releases.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com

Referencias de RealVNC: [abrir el visor mediante argumentos](https://help.realvnc.com/hc/en-us/articles/360004334431-How-do-I-launch-RealVNC-Viewer-connections-from-a-shortcut-the-command-line-or-automatically-when-I-log-in-on-my-computer), [esquemas de autenticación](https://help.realvnc.com/hc/en-us/articles/360002251297-RealVNC-Server-Parameter-Reference), [URI móvil](https://help.realvnc.com/hc/en-us/articles/37090410046109-Release-Notes-RealVNC-Connect-for-Mobile).
