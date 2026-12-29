# PRINTER-TAB 1.1.3 · Actualizar todas las PCs desde la consola

La consola permite guardar una versión objetivo para toda la flota. No necesitas ir a cada PC e instalar el EXE si el cliente ya tiene un actualizador compatible y se comunica con el servidor.

## Cómo usarlo

1. Actualiza únicamente el servidor central con **PRINTER-TAB-Servidor-1.1.3.exe**, conservando sus datos y respaldo.
2. Entra como administrador en Inventario → **Actualizar PCs**.
3. Indica **1.1.3** y pulsa **Actualizar todas las PCs**. Se comprueban los paquetes oficiales x64 y x86 antes de guardar la orden.
4. La consola asigna las actualizaciones compatibles y conserva el objetivo para las PCs desconectadas o que se registren después. Cada una elige su arquitectura, descarga y verifica su paquete e instala cuando no tiene operaciones pendientes.
5. Consulta el estado: pendiente, descargando, en espera, instalando, actualizada o error. **Actualizada** requiere que la PC reporte que ejecuta la versión objetivo o una posterior.

Las PCs anteriores a 1.1.2 que ya tienen actualizador reciben la orden mediante su agente activo, sin tener que instalar otro EXE manualmente. Desde 1.1.2 basta mantener el panel abierto o en la bandeja, incluso con impresión detenida. La política no depende de una conexión directa del servidor a la PC: usa la comunicación habitual del cliente por LAN, ZeroTier o Radmin.

Una PC apagada, con PRINTER-TAB completamente cerrado y sin agente residente, no puede recibir una orden solo por tener VPN. La orden queda pendiente hasta que se comunique. Las ediciones sin actualizador compatible, incluidas las antiguas XP/7, requieren una intervención inicial compatible; esta edición moderna no se presenta como un instalador para esos sistemas. El servidor central queda excluido del paquete de clientes.

## Errores y control del despliegue

- **Reintentar fallidas** crea una nueva orden para las PCs que fallaron, después de corregir la causa. No se repiten instalaciones fallidas continuamente ni se duplican órdenes en curso.
- **Desactivar nuevas órdenes automáticas** deja de asignar el objetivo a otras PCs. Las órdenes que ya fueron enviadas continúan; el botón lo advierte antes de confirmar.
- Se conserva la actualización de un grupo seleccionado y la consulta de la versión oficial.
- El objetivo sobrevive al reinicio del servidor. Las versiones iguales o posteriores no se reinstalan ni se degradan.

La instalación conserva las comprobaciones HTTPS/SHA256, la carpeta instalada, la espera por impresiones y soporte en curso, los diagnósticos y la recuperación de la versión anterior. Windows puede solicitar autorización cuando la ubicación o el componente la requiere; no se omite la seguridad de Windows ni se guardan contraseñas de cuentas locales.

## Funciones existentes y APK

Se conservan impresión, inventario, QR existentes, Servicios, respaldos y soporte remoto de 1.1.2. No se modifican las credenciales ni la autenticación del RealVNC existente. Los detalles de esos componentes y permisos están en la [guía 1.1.2](PRINTER-TAB-1.1.2.md).

La APK adjunta sigue siendo **0.7.1**, con la misma firma. Incluye el aviso **Tienes una actualización · Descargar y actualizar** y las comprobaciones de paquete y firma antes de abrir la instalación de Android. Android requiere confirmar la instalación. Las APK anteriores a 0.7.1 necesitan esa primera actualización para incorporar el aviso; no se declara una versión Android nueva en esta publicación.

## Validación

Se aprobaron **30 pruebas enfocadas** de política de flota y actualizadores: persistencia, clientes desconectados y nuevos, compatibilidad, exclusiones, permisos, ausencia de duplicados, reintentos y confirmación por versión real. Se comprueban los paquetes servidor x64 y clientes x64/x86 con sus runtimes incluidos. Son pruebas con datos sintéticos; no se ha desplegado esta edición en las PCs reales de la organización desde el entorno de desarrollo.

Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com
