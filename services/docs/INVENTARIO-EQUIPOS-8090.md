# Inventario de Sistemas: carga masiva y bajas

1. En **Equipos → Carga masiva**, descarga el layout CSV. Sustituye las filas
   de ejemplo por tus equipos y conserva los encabezados.
2. Captura una fila por equipo. **Sucursal**, **Área** y **Equipo** son
   obligatorios. Puedes mezclar sucursales y áreas en el mismo archivo.
   Guarda como CSV UTF-8. La app admite coma o punto y coma como separador
   y hasta 1,000 filas por archivo (300 KB).
3. Pulsa **Revisar archivo**, corrige las filas marcadas y pulsa
   **Aplicar importación**. No se guardan filas si hay errores.
   Los equipos existentes no se duplican ni se reactivan. Si un equipo
   activo ya existe y no tiene área, el archivo puede completar ese dato.
4. Filtra el catálogo por sucursal o área. Como administrador, usa
   **Editar** para corregir una ficha o **Dar de baja** para retirar un
   equipo. Escribe el motivo y, si aplica, selecciona un sustituto activo de
   la misma sucursal. La baja conserva la ficha y las hojas anteriores.

Si Excel muestra todo en una sola columna, importa el archivo desde
**Datos → Desde texto/CSV** y elige punto y coma como delimitador.
Si las series contienen ceros iniciales, edita esa columna como texto.

Para instalar la actualización portable, cierra el EXE anterior y coloca el
nuevo junto a `Datos-ServiciosMiPan`. Conserva esa carpeta completa. El
puerto sigue siendo 8090.
