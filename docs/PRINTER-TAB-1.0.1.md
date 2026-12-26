# PRINTER-TAB 1.0.1 · Soporte remoto en ventana independiente

Actualización estable sobre 1.0.0. Conserva impresión, inventario, QR, respaldos, Servicios y administración de equipos.

## Instalar

1. Descarga un respaldo y cierra PRINTER-TAB durante la instalación.
2. En el servidor x64 instala **PRINTER-TAB-Servidor-1.0.1.exe**, con el mismo usuario Windows y encima de la versión anterior. Abre el panel e inicia el servidor. No restablezcas cuentas ni repitas la migración de Servicios.
3. Actualiza también **la PC que controlarás**: instalador normal para x64 o `-x86` para Windows 10 de 32 bits. Desde Inventario → Actualizar PCs puedes enviar la versión estable **1.0.1** a los clientes compatibles y conectados. El kit permite la actualización manual inicial.
4. En la consola entra en **Soporte remoto**, guarda tu credencial protegida si todavía falta y pulsa **Abrir ventana remota**. Permite la ventana emergente para este servidor.

El servidor activo necesita su instalador completo durante una pausa. No envíes el instalador de cliente al servidor. XP y Windows 7 conservan sus ediciones anteriores de impresión e inventario; esta mejora de escritorio corresponde al cliente moderno Windows 10/11 y servidores compatibles.

## Mejoras

- Ventana independiente del navegador, con escritorio amplio y pantalla completa. No exige instalar un visor VNC adicional.
- Canal WebSocket continuo para imágenes JPEG binarias y entradas de teclado/ratón. El control no espera a que termine la siguiente captura ni realiza una nueva consulta HTTP por cada imagen.
- Modo **Rápido**: hasta 1280 × 800, JPEG de menor tamaño. **Texto más claro**: hasta 1600 × 1000. La frecuencia máxima solicitada es 10 imágenes por segundo; la velocidad real depende de la PC y de LAN/VPN.
- Solo envía imágenes cuando cambian y evita acumular capturas pendientes. Al minimizar la ventana se pausa la captura. Durante un trabajo de impresión reduce su frecuencia para priorizar la impresión.
- La sesión permanece mientras el visor y el agente siguen conectados y autorizados. Cerrar la ventana, detener soporte, revocar el acceso o perder la conexión termina la sesión y libera las teclas presionadas.
- **Modo compatible** conserva el visor anterior para equipos sin el canal nuevo. Para aprovechar el canal rápido deben estar actualizados tanto el servidor como la PC destino.
- Se conserva el envío de archivos de hasta 10 MB desde la consola de soporte, sin apertura ni ejecución automática.
- La actualización automática se pospone mientras hay soporte activo. Restaurar un respaldo cierra las sesiones existentes.

El acceso sigue reservado a los perfiles administradores autorizados. La ventana recibe una autorización de un solo uso y alcance limitado; no recibe la contraseña ni el token general de la consola. La credencial guardada mantiene la protección DPAPI. Se conserva el indicador visible en la PC, su botón para detener y el historial de auditoría. No incluye acceso oculto.

Usa HTTPS o la VPN para cifrar el tráfico. Se utiliza el mismo servidor y puerto 8765; si hay un proxy delante debe permitir WebSocket. Se respetan UAC, pantallas protegidas y políticas de Windows. El control de tablets como destino y desde la APK requiere una etapa adicional.

## Validación

Pruebas de conexión WebSocket real sobre servidor temporal con imágenes y escritorio simulados: entrega binaria, entrada independiente, cambio de calidad, pausa, cierre, revocación, autorización de un solo uso, restricción por equipo y rechazo de otro origen. Prueba visual automatizada de la ventana y del modo compatible. No se capturaron escritorios reales ni se apagaron equipos o cambiaron contraseñas de Windows durante estas pruebas. El informe adjunto documenta los resultados del paquete publicado.

La APK 0.6.6 mantiene su firma y funcionamiento; esta publicación mejora el soporte de Windows.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
