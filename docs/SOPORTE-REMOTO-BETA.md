# PRINTER-TAB 0.9.6-beta.6 · Soporte remoto y envío Android

Beta separada de la versión estable 0.9.5. Incluye las mejoras de impresión de beta.5 y las funciones anteriores de inventario y Mantenimientos.

## Soporte desde la consola

1. Descarga un respaldo y conserva el instalador anterior.
2. Con PRINTER-TAB cerrado, instala `PRINTER-TAB-Servidor-0.9.6-beta.6.exe` en el servidor y las PCs Windows x64 que recibirán soporte, sobre su instalación actual y con el mismo usuario Windows. Para una PC Windows 10 de 32 bits usa `PRINTER-TAB-Cliente-0.9.6-beta.6-x86.exe`. Conservan su vinculación; una PC cliente no necesita crear otro servidor.
3. Abre el panel e inicia el agente de impresión en la PC destino. Espera hasta 15 segundos a que reporte la capacidad nueva. Las ediciones especiales XP/7 anteriores no incorporan este módulo.
4. Entra como **Administrador o Superadministrador** en la consola y abre **Soporte remoto**, disponible en el encabezado o en `http://IP:8765/soporte`.
5. Abre **Credencial guardada de soporte**, escribe una vez **tu contraseña actual de PRINTER-TAB** y pulsa Guardar. No es la contraseña de inicio de sesión de Windows.
6. Busca la PC, elige **Solo ver pantalla** o **Ver y controlar**, y pulsa Conectar. Al llegar la solicitud, la PC muestra un aviso visible con el administrador y un botón **Detener soporte**. El módulo no captura la pantalla hasta confirmar que pudo mostrar ese aviso.
7. En modo control, haz clic en la imagen para enviar el teclado. Admite puntero, botones, rueda, teclas y texto. La sesión termina desde la consola, desde el aviso local, al cerrar el visor, por pérdida de conexión, revocación del acceso o al alcanzar 15 minutos.

Es un escritorio interactivo de funcionamiento similar a VNC, integrado en el agente de PRINTER-TAB; **no instala un servidor VNC externo**. Utiliza el servidor y las rutas LAN/ZeroTier/Radmin ya configuradas, mediante conexiones salientes del agente. No abre un puerto 5900 ni requiere dirección pública o dominio. El servidor debe ser alcanzable por la PC y por el navegador.

El agente comparte el escritorio del usuario que lo ejecuta. No inicia sesión en Windows, no eleva permisos y no elude UAC ni la pantalla protegida: esas pantallas pueden necesitar atención local. No incluye transferencia de archivos, portapapeles compartido, audio, grabación ni control de tablets. Está pensado para asistencia, con imágenes hasta 1600×1000 a aproximadamente dos actualizaciones por segundo, según red y PC; no para video de alta frecuencia.

## Cómo se protege la credencial

El servidor valida tu contraseña de PRINTER-TAB antes de guardarla. Windows la protege con **DPAPI en el ámbito del usuario Windows que ejecuta el servidor**, vinculada además a la identidad de ese servidor. Se guarda fuera de la base de datos en `remote-credentials.json`; no se devuelve al navegador, no va a GitHub, no se registra en auditoría y no se incluye en el respaldo de la base de inventario.

Cada administrador guarda su propia credencial. Una contraseña nueva requiere volver a guardarla. La opción **Olvidar mi credencial** la retira y finaliza sus conexiones. Después de migrar a otra PC o a otro usuario Windows debe capturarse de nuevo; no se cambia la protección para hacerla portable. El servidor continúa exigiendo una sesión vigente de la consola y un perfil permitido en cada operación. Auditor y Sistemas no tienen acceso remoto.

Las imágenes y entradas se mantienen únicamente en memoria durante la conexión. La auditoría conserva administrador, PC, inicio, cierre y motivo; no guarda imágenes, contraseñas ni el texto escrito. Los eventos llevan secuencia y confirmación para evitar repetir clics o teclas después de una respuesta perdida. El agente libera teclas y botones al desconectar. Una instancia nueva del agente no reanuda una sesión anterior.

DPAPI protege el almacenamiento. Para proteger también el tráfico utiliza **HTTPS o la VPN**; HTTP en una LAN por sí solo no cifra la pantalla ni las credenciales.

## APK 0.6.6: imprimir con la pantalla de PRINTER-TAB cerrada

Instala `PRINTER-TAB-Android-0.6.6.apk` sobre la APK existente. Conserva el paquete y la firma original y aumenta su versión de actualización.

- La búsqueda de impresoras dispone de un ejecutor diferente al envío; una búsqueda lenta ya no ocupa la cola que sube el PDF.
- Antes de enviar, el documento y sus datos se conservan en almacenamiento privado. Se programa un trabajo de Android para reanudar envíos pendientes sin depender de la Activity ni de abrir la APK. En Android 12 o posterior solicita ejecución acelerada cuando hay cuota y utiliza una tarea normal si no la hay.
- La tarea se conserva para reinicio y reintenta errores de red con espera creciente. El servicio de impresión sigue intentando el envío inmediato.
- El envío normal y el de segundo plano comparten el mismo bloqueo e identificador. Una respuesta perdida se reintenta con ese identificador. Una confirmación guardada no vuelve a enviar el PDF al abrir la pantalla. Los trabajos quedan vinculados a su cuenta; una revinculación no envía automáticamente documentos de otra cuenta.

Android puede demorar tareas por ahorro de batería, cuotas o restricciones del fabricante; una aplicación forzada a detenerse no puede trabajar hasta volver a abrirse. La VPN también debe permanecer conectada en segundo plano. Si el dispositivo corta ZeroTier o la APK al apagar la pantalla, revisa sus opciones de batería y permite actividad en segundo plano para ambas. No es necesario tener abierta la pantalla de PRINTER-TAB para que funcione la nueva cola, pero sí que Android permita ejecutar el trabajo y exista conexión.

Referencia de funcionamiento: [JobInfo y tareas aceleradas de Android](https://developer.android.com/reference/android/app/job/JobInfo.Builder) y [ciclo de vida de PrintService](https://developer.android.com/reference/android/printservice/PrintService).

## Validación y recuperación

Las pruebas usan PCs, cuentas, imágenes y documentos sintéticos en carpetas temporales. Incluyen la bóveda DPAPI real de Windows con contraseña de prueba, permisos por perfil, aislamiento entre PCs y administradores, secuencias de entrada, revocación, caducidad, lectura sin control, el aviso local obligatorio y el visor en un navegador. No ejecutan el aviso ni inyectan entrada en esta PC: la captura y el control del escritorio se simulan.

La cola Android se prueba por HTTP con pérdida de respuesta, concurrencia, persistencia, cancelación y cambio de cuenta. La APK se compila y firma; **queda pendiente validar impresión con pantalla apagada y ahorro de batería en una tablet real**, además de una sesión completa de escritorio en PCs de prueba. No se instalaron programas ni se imprimió en equipos de producción durante estas pruebas.

Prueba primero en una PC de validación. Se conserva **Inicio → PRINTER-TAB → Regresar a versión anterior**, que recupera los archivos del programa. Conserva también el respaldo de datos; no restablezcas la cuenta ni repitas la migración de Servicios para regresar de versión.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
