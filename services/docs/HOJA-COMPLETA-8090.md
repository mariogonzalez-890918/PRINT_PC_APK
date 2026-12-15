# Hoja completa, evidencias y dos firmas · 8090

Ejecutable: `MiPan-Servicios-8090-Hojas.exe`. Es portable y se ejecuta en el
equipo que actuará como servidor. Conserva el puerto 8090.

## Actualizar

1. Descarga un respaldo desde la aplicación y conserva su contraseña.
2. Cierra el EXE anterior en el servidor.
3. Copia el nuevo EXE a la misma carpeta que contiene `Datos-ServiciosMiPan`.
4. Conserva completa esa carpeta y abre solo el nuevo EXE.
5. Recarga la página en los celulares.

No requiere reinstalar, borrar bases ni editar claves. Conserva las cuentas,
las contraseñas, los servicios, los documentos y los respaldos existentes.

## Firmas personales

Mario y Antonio deben entrar cada uno con su cuenta y abrir «Mi firma de
técnico». Seleccionan un PNG o JPG de su propia firma (máximo 1 MB, máximo
4 megapíxeles), confirman que les pertenece y pulsan «Guardar mi firma».
La firma debe tener tinta oscura sobre fondo blanco o transparente.
El servidor recorta el espacio en blanco y guarda la imagen cifrada.

## Capturar, fotografiar y firmar

1. Captura la hoja y guárdala. Se conserva el número de ticket, pero se
   retiraron del formulario ID y URL del ticket, inventario y estados
   anterior y posterior del equipo. Los valores históricos no se borran.
2. En «Evidencias», usa «Tomar foto de evidencia» en el celular o «Elegir
   foto o PDF». Máximo 10 MB por archivo. La cámara depende del selector
   de archivos del navegador; si no se abre, toma la foto con la cámara
   del teléfono y selecciónala desde la galería.
3. Revisa diagnóstico, actividades, materiales, pruebas y resultado.
   Guarda en «Resuelto, pendiente de firma».
4. El técnico responsable marca que autoriza aplicar su propia firma a
   esa hoja y pulsa «Firmar en este celular».
5. El receptor revisa toda la hoja y las fotos, escribe su nombre,
   confirma la recepción y dibuja su firma. Pulsa «Confirmar y firmar».
6. Descarga la hoja firmada desde esa pantalla o desde la hoja de servicio.

El PDF incluye el logo de Mi Pan en cada página, los datos capturados,
las actividades y sus minutos, materiales y cantidades, fotografías
visibles y las dos firmas con nombre, fecha y hora. Los documentos PDF
adjuntos como evidencia se incluyen como archivos anexos dentro del PDF;
algunos lectores móviles solo muestran esos anexos en un lector de escritorio.

«Descargar hojas detalladas» genera copias de consulta. El original firmado
se descarga con «Descargar hoja firmada» y conserva su hash e integridad.
Los PDF anteriores no se reescriben. Una versión que nunca registró firma
de técnico muestra esa ausencia; no se aplica una firma retrospectivamente.
Las correcciones requieren una nueva versión y una nueva firma del receptor.

## Verificación

Pruebas con datos temporales: firmas independientes de ambos técnicos,
autorización del responsable, rechazo de CSRF y orígenes ajenos, firma
directa con sesión iniciada, fotografías y anexos PDF, generación del PDF,
conservación de versiones previas y respaldo/restauración de firmas,
evidencias y documentos. El formato de muestra usa datos y trazos sintéticos.
