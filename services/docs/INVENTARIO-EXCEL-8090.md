# Inventario en Excel · Mi Pan

En **Equipos → Carga masiva**, puedes descargar la plantilla con ejemplos o
descargar el inventario actual como Excel. Los filtros de sucursal y área
se aplican a la descarga del inventario.

- **Plantilla:** reemplaza las filas de ejemplo con tus equipos y sube el
  archivo `.xlsx` directamente. También funciona el CSV anterior.
- **Inventario actual:** edita la hoja **Equipos**, mantén su encabezado y
  escribe **Agregar**, **Actualizar** o **Baja** en la columna **Acción**.
  Deja la acción vacía si la fila no requiere cambios. No cambies el ID
  de una ficha exportada. En una fila nueva, deja el ID vacío.
- En **Condición**, usa **Nuevo**, **Posible upgrade** u **Obsoleto**. La
  condición es independiente del estado Activo/Baja. Para retirar un
  equipo escribe **Baja** y llena **Motivo de baja**.
- Pulsa **Revisar archivo** y luego **Aplicar importación**. Si hay errores,
  corrígelos antes de aplicar. Hasta 1,000 filas por archivo. Solo el
  administrador puede actualizar o dar de baja fichas desde Excel.

Los archivos exportados incluyen instrucciones en una segunda pestaña.
La aplicación solo importa la primera hoja. Una baja conserva su historial
y deja de ofrecer el equipo para hojas nuevas.

Para actualizar, cierra el EXE anterior y ejecuta el nuevo en la misma
carpeta del servidor. Conserva `Datos-ServiciosMiPan` y mantén el puerto 8090.
