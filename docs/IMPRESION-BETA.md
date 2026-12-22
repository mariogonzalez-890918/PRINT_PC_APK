# PRINTER-TAB 0.9.6-beta.5 · Menos espera para imprimir

Publicación de prueba separada de la estable 0.9.5. Incluye las correcciones de migración y acceso a Mantenimientos de las betas anteriores. No modifica los QR existentes ni la APK.

## Qué cambia

- La recepción de trabajos continúa mientras se consultan el estado del servidor o se envía el inventario. Una consulta lenta ya no ocupa el hilo que imprime.
- La lista de impresoras se consulta en segundo plano. Para cada trabajo se reutiliza un resultado positivo de hasta 45 segundos; si falta la impresora o el resultado caducó, se consulta Windows antes de imprimir. Nunca se selecciona otra impresora por defecto.
- Los dos intervalos de espera periódica, recepción en la PC destino y envío desde las colas Windows, bajan de 3 a 1 segundo. Esto reduce la espera programada; no garantiza un tiempo de salida física.
- El servidor añade un índice sobre PC, estado y fecha de la cola, conservando los trabajos y su orden.
- El registro del agente muestra tiempos de descarga, preparación y respuesta del controlador. «Enviado» sigue significando entrega al controlador, sin confirmar la salida del papel.

Se conserva el identificador de cada trabajo, su marca de procesamiento y la prohibición de repetir automáticamente una impresión cuya entrega sea incierta. Un envío de inventario fallido se reintenta en segundo plano después de al menos 30 segundos, manteniendo la solicitud original.

## Dónde instalar

1. Descarga un respaldo desde la consola y conserva el instalador anterior.
2. En el servidor y las PCs **Windows x64** que comparten o envían impresiones, instala `PRINTER-TAB-Servidor-0.9.6-beta.5.exe` sobre la instalación existente, con el mismo usuario Windows. Cierra primero PRINTER-TAB. Incluye Servicios para el servidor; una PC cliente continúa con su vinculación anterior y no necesita crear un servidor ni migrar datos.
3. Para una PC cliente **Windows 10 de 32 bits (x86)** utiliza `PRINTER-TAB-Cliente-0.9.6-beta.5-x86.exe`. Esta edición no incluye el motor de Servicios. El instalador x64 no corresponde a Windows de 32 bits; Windows 11 requiere la edición x64.
4. Abre PRINTER-TAB e inicia la impresión. **Actualizar solo el servidor no optimiza los agentes antiguos**: actualiza especialmente la PC donde está instalada la impresora. Para imprimir desde Word/Chrome, actualiza también la PC emisora que usa las colas PRINTER-TAB.
5. Android conserva la APK 0.6.5: sus trabajos aprovechan la mejora en la PC que imprime. Los clientes especiales XP/7 conservan su edición anterior; esta beta no cambia sus ejecutables ni promete estas mejoras en ellos.

No es una actualización masiva automática: prueba primero en un servidor de validación con copias y una PC cliente. Después verifica un documento desde Android y otro desde Word/Chrome, observando el tiempo hasta que empieza la impresión y el registro del agente. Las pruebas del proyecto utilizan documentos y controladores simulados; no validan la velocidad del controlador, papel o red de cada sucursal.

## Regresar a la versión anterior

El instalador conserva el mecanismo existente de respaldo y recuperación de archivos del programa. Con PRINTER-TAB cerrado, utiliza **Inicio → PRINTER-TAB → Regresar a versión anterior**, o reinstala el instalador anterior. Esta recuperación del programa no sustituye el respaldo de los datos ni restaura una base de inventario a otra fecha. No restablezcas la cuenta, los QR ni repitas una migración de Servicios para regresar de versión.

## Soporte remoto

Esta beta no incluye un motor VNC ni conexiones remotas nuevas. La opción solicitada de guardar una credencial de soporte protegida para el administrador queda pendiente de implementación; no se guardan contraseñas de acceso remoto con esta actualización.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
