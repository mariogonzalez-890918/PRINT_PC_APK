# PRINTER-TAB 1.1.1 · VNC integrado

Corrección del instalador 1.1.0: restaura la ruta de módulos del runtime. La compilación ahora ejecuta la comprobación usando el runtime real de cada paquete antes de crear el EXE. El instalador conserva recuperación y guarda un diagnóstico si la comprobación falla. No borres datos ni desinstales la versión anterior: instala esta edición encima.

Actualiza primero el servidor y después las PCs. Incluye servidor/visor TightVNC 2.8.91 para Windows y APK PRINTER-TAB 0.7.0 con visor propio basado en noVNC 1.7.0 y componente oficial droidVNC-NG 2.22.3 incluido para recibir soporte.

## PCs

1. Instala encima la edición servidor o cliente x64/x86 correcta; conserva la cuenta Windows y los datos.
2. En clientes vinculados, la actualización prepara VNC automáticamente. Autoriza Windows una vez si solicita administrador. No escribe contraseñas de Windows en PRINTER-TAB.
3. Abre Soporte técnico, entra con tu correo y la contraseña REMOTA ya configurada, y haz doble clic en un equipo preparado. La lista se actualiza cada 15 segundos y prueba rutas LAN/VPN simultáneamente.

El visor nativo está incluido: no depende de la marca del VNC Viewer que tengas instalado ni exige instalar otro visor manualmente. Un visor existente por sí solo no permite recibir soporte: el destino necesita un servidor. No se cambia una configuración TightVNC externa; puede vincularse desde Opciones avanzadas → Vincular servidor VNC existente en ESTA PC usando su contraseña existente de 8 caracteres y el puerto 5900. Si existe otro registro en la consola, un administrador debe retirarlo antes de cambiar su credencial.

Al migrar desde el componente anterior se conserva una copia cifrada de su configuración. No se desinstala ni altera RustDesk externo; los destinos anteriores siguen siendo compatibles. VNC nuevo usa 5900 y el componente anterior usa 21118. Las desactivaciones explícitas se conservan.

## Tablets y celulares Android

Instala PRINTER-TAB-Android-0.7.0.apk encima de la APK anterior; conserva la firma y la vinculación.

- **Dar soporte:** Soporte técnico → Conectar a un equipo → seleccionar. El visor VNC abre dentro de PRINTER-TAB; no necesitas instalar VNC Viewer en la tablet para controlar una PC u otra tablet preparada.
- **Recibir soporte:** Soporte técnico → Recibir soporte en esta tablet. Instala el componente incluido, ábrelo y autoriza Accesibilidad. Copia su Access key / clave de integración una vez, pégala en PRINTER-TAB y pulsa Iniciar y registrar. PRINTER-TAB genera y guarda cifrada la contraseña propia y registra sus direcciones automáticamente cuando el componente confirma el inicio. No necesitas escribir IP ni contraseña VNC.
- Android debe autorizar instalar el componente y compartir pantalla. Estos permisos y los indicadores visibles no se omiten. La autorización de pantalla puede solicitarse en cada inicio del componente según Android.
- Para suspenderlo usa Detener soporte de esta tablet o el control visible del componente. No se promete control antes de que Android conceda los permisos ni mientras el sistema haya detenido el componente.

La preparación de Android es guiada y requiere esa clave inicial de integración; no es una instalación completamente silenciosa. Se incluyen la APK compañera y su licencia, sin descargas adicionales para este paso.

## Red y seguridad

Usa una LAN de confianza o ZeroTier/Radmin conectados en ambos extremos. No abras 5900 a Internet. VNC clásico limita su credencial efectiva a 8 caracteres y no cifra la pantalla: la confidencialidad del trayecto depende de la VPN o de la red de confianza. Las credenciales son propias por equipo, nunca la contraseña universal de TI. No se incluye ninguna contraseña real dentro del instalador o de Git.

La contraseña de acceso a PRINTER-TAB y la contraseña REMOTA de TI se conservan separadas. El servidor mantiene credenciales de dispositivos con DPAPI; el cliente Windows mantiene su estado con DPAPI CurrentUser. La instalación elevada recibe solamente una solicitud temporal protegida, nunca tokens de cuenta. El formato obfuscado del proveedor no sustituye el cifrado: los archivos temporales del visor tienen permisos explícitos y se eliminan cuando cierra.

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
