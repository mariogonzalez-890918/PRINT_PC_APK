# Inventario TI y respaldo desde la aplicación

Actualización portable: `MiPan-Servicios-8090-Inventario-Respaldos.exe`.

## Actualizar el servidor

1. Cierra la ventana del servidor anterior.
2. Coloca el EXE nuevo en la misma carpeta del anterior, junto a `Datos-ServiciosMiPan`. No borres ni muevas esa carpeta.
3. Abre el EXE nuevo. Solo debe quedar una instancia abierta. El puerto continúa en 8090.

## Subir respaldo

Entra como administrador y abre **Respaldos → Subir respaldo**. Selecciona el `.gmpportable`, escribe su contraseña, marca la confirmación y pulsa **Subir respaldo y restaurar**.

Se comprueban cifrado, integridad de archivos, base de datos y documentos antes de cambiar los datos activos. Con contraseña incorrecta o archivo dañado no se sustituye la información. La aplicación reinicia el servidor y cierra las sesiones; vuelve a entrar con las cuentas del respaldo. La carpeta de datos anterior, con su clave, queda guardada dentro de `Datos-ServiciosMiPan/Datos-anteriores-…`, para recuperación. No se modifica el respaldo original ni se cambian las contraseñas de las cuentas.

Para otro servidor, abre el EXE, entra como administrador y usa esta misma opción. No necesitas instalar PostgreSQL. La dirección de red se detecta en el equipo de destino. La ventana del servidor debe permanecer abierta.

Los nuevos respaldos aceptan una contraseña de **4 a 256 caracteres**. Se conservan compatibles los respaldos anteriores con contraseña más larga. La subida web admite hasta 2 GB; los archivos mayores pueden restaurarse mediante el método anterior de arrastrar el respaldo sobre el EXE en una carpeta nueva.

## Inventario TI

La ficha de equipos y el Excel incorporan las 30 columnas de la hoja **Inventario TI** suministrada: SKU, ID patrimonial, categoría, tipo, clasificación, marca, modelo, serie, nombre, notas, CPU, RAM, discos, sistema operativo, antivirus, Office, conexión, compra, sucursal, área, ubicación, responsable, estado y fechas. Estos campos pertenecen al inventario; el formulario de servicio conserva su estructura.

- **Descargar plantilla de Excel:** columnas separadas y encabezados del inventario TI.
- **Descargar inventario actual:** las mismas columnas más Condición, Acción, ID del equipo y Motivo de baja.
- Para agregar: Acción **Agregar**, sin ID del equipo.
- Para actualizar: Acción **Actualizar**, conserva el ID del equipo.
- Para retirar: Acción **Baja**, conserva el ID y escribe el motivo. Se conserva el historial.
- Sin Acción en el archivo descargado: la fila se omite.
- Condición: Nuevo, Posible upgrade u Obsoleto.

También se acepta directamente el archivo original de 30 columnas: en la revisión se identifican coincidencias por SKU, ID patrimonial o serie en sucursal y se proponen altas o actualizaciones. No se importan las otras hojas de movimientos, reportes o mantenimientos de esa aplicación. Deben existir las sucursales y completarse sucursal, área y nombre del equipo. Primero **Revisar archivo**, después **Aplicar importación**. Si hay errores, no se guarda ninguna fila.

Las plantillas anteriores de 9 y 14 columnas continúan siendo aceptadas. Se conservan los datos técnicos existentes al actualizar con esos formatos.
