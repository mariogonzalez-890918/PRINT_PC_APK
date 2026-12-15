# Printer Tab y Mantenimientos · Grupo Mi Pan

## Archivos y servidor

Ambos programas permanecen en **192.178.0.220**:

- Printer Tab **8765**: actualizar con `PRINTER-TAB-Instalador-0.9.4.exe`.
- Mantenimientos **8090**: actualizar con `MiPan-Servicios-8090-PrinterTab.exe`.
- 8080 y 8766 conservan sus otros proyectos.

Solo se actualiza el servidor de Printer Tab. Sus clientes de impresión y la APK conservan su protocolo y no necesitan actualizarse para esta integración.

Antes de actualizar descarga un respaldo de cada aplicación. Cierra sus ventanas y actualiza Printer Tab usando el mismo usuario y ubicación, sin restablecer su cuenta. Coloca el EXE de Mantenimientos junto a su carpeta **Datos-ServiciosMiPan**, conservándola completa. No copies las bases de datos de una aplicación encima de la otra. Se conservan usuarios, contraseñas, activos, QR, servicios, evidencias y documentos anteriores.

## Vincular una sola vez

1. Abre ambos servidores.
2. En Printer Tab entra como superadministrador y abre **Inventario → Mantenimientos → Mostrar / generar clave de vinculación**.
3. Copia esa clave en **Mantenimientos → Printer Tab → Conectar Printer Tab**. Esta clave vincula aplicaciones; no sustituye las contraseñas de los usuarios.
4. Pulsa **Revisar coincidencias**. Se comparan SKU (incluidos sus aliases), ID patrimonial y serie válida con sucursal. Un nombre por sí solo no autoriza una asociación.
5. Revisa los conflictos. Puedes seleccionar explícitamente una ficha anterior si corresponde al mismo equipo. Un activo ya vinculado no se reasigna a otra ficha automáticamente.
6. Pulsa **Aplicar vinculación revisada**. Las unidades nuevas reciben una ficha vinculada al ID estable del activo de Printer Tab; las existentes conservan su ID e historial. No se fusionan ni borran filas.

Durante esta primera vinculación se completan campos vacíos. Los valores distintos ya capturados se conservan en cada aplicación; se toma una referencia para detectar los cambios posteriores.

## Cambios en ambos sentidos

Con ambos servidores abiertos, se revisan los equipos vinculados cada **30 segundos**. También está **Sincronizar ahora**. Se sincronizan los datos compartidos de la ficha: nombre, sucursal, área, ubicación, responsable, identificación patrimonial, serie, marca, modelo, categoría, tipo, clasificación, características técnicas y estado. Un cambio de categoría/tipo debe usar el catálogo válido de Printer Tab. Los campos inexistentes en la otra aplicación (por ejemplo, costo de adquisición) permanecen en su aplicación original.

Si un campo cambia en ambos sistemas antes de sincronizarse y queda distinto, se detiene ese equipo para revisión. En Mantenimientos → Printer Tab puedes elegir **Conservar datos de Printer Tab** o **Conservar datos de Mantenimientos**. Los cambios en campos diferentes pueden replicarse juntos. Si el dato volvió a cambiar antes de resolverlo, se pide actualizar la revisión.

El SKU lo genera Printer Tab y mantiene aliases al reclasificar; no se sobrescribe con un SKU manual diferente. La próxima revisión calculada por los mantenimientos de Printer Tab se consulta desde su origen. Las activaciones de equipos inactivos se autorizan desde Printer Tab; no hay reactivaciones automáticas desde una ficha vieja.

## Quitar y dar de baja

Dar de baja una ficha vinculada en Mantenimientos también da de baja el activo original en Printer Tab. Sus QR se suspenden y se conserva el historial.

**Eliminar/quitar un equipo vinculado en Printer Tab ahora lo archiva como baja**, conservando el activo, sus movimientos y mantenimientos allí. La baja se refleja en Mantenimientos, conservando todas sus hojas, evidencias, firmas y PDF. Los equipos sin vincular conservan la función de eliminación de Printer Tab anterior: el aviso distingue ambos casos.

Una caída de conexión o una lista incompleta no se interpreta como eliminación. Las bajas no se convierten en nuevas altas ni se reactivan durante la sincronización. La revisión inicial se vuelve a usar para nuevas unidades, evitando altas automáticas ambiguas.

## Hojas desde Printer Tab

En **Inventario → Mantenimientos** busca el activo o abre su ficha y usa **Hojas de servicio · Mantenimientos**. Puedes consultar el historial de hojas y abrir una nueva con su equipo/sucursal cargados. El documento, las evidencias y las firmas siguen en Mantenimientos; el enlace abre esa aplicación y solicita su sesión cuando corresponda. Se conservan los permisos y cuentas independientes de ambas aplicaciones.

## Respaldos y recuperación

Se mantiene el respaldo propio de cada aplicación. Las claves de integración y referencias quedan incluidas en sus bases; Mantenimientos cifra su clave usando el archivo interno que ya viaja con el respaldo `.gmpportable`. Conserva respaldos de **ambas** aplicaciones para recuperarlas juntas en otro servidor. No generes una nueva identidad de servidor sobre datos existentes. Las contraseñas de respaldo de Mantenimientos siguen aceptando desde cuatro caracteres.

La integración usa HTTP solo por la dirección de retorno local **127.0.0.1** entre procesos del mismo servidor. No abre otro puerto ni desactiva CSRF, CORS, permisos de impresión o autenticación. La clave no se coloca en los enlaces ni en los registros técnicos.
