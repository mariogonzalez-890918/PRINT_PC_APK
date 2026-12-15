export const equipmentColumns=['Sucursal','Área','Equipo','Tipo','Marca','Modelo','Serie','Responsable','Ubicación'];
export const inventoryColumns=[...equipmentColumns,'Condición','Acción','ID del equipo','Motivo de baja','Estado'];
export const equipmentConditions=['Nuevo','Posible upgrade','Obsoleto'] as const;
// The inventory interchange follows the user's Inventario TI workbook. Service forms stay unchanged.
export const tiFields=[['sku','SKU'],['patrimonialId','ID patrimonial'],['category','Categoría'],['equipmentType','Tipo de equipo'],['classification','Clasificación'],['brand','Marca'],['model','Modelo'],['serial','Número de serie'],['equipmentName','Nombre del equipo'],['technicalNotes','Notas técnicas'],['cpu','CPU'],['ramType','Tipo RAM'],['diskType','Tipo disco'],['diskConnection','Conexión disco'],['system','Sistema'],['osVersion','Versión SO'],['antivirus','Antivirus'],['office','Office'],['officeVersion','Versión Office'],['ramGB','RAM GB'],['storageGB','Almacenamiento GB'],['connection','Conexión'],['purchaseDate','Compra'],['branch','Sucursal'],['area','Área'],['location','Ubicación'],['responsible','Responsable'],['operatingState','Estado'],['nextReview','Próxima revisión'],['retiredAt','Baja UTC']] as const;
export const tiColumns=tiFields.map(([,label])=>label);
export const tiExportColumns=[...tiColumns,'Condición','Acción','ID del equipo','Motivo de baja'];
export const tiDetailKeys=tiFields.map(([key])=>key).filter(key=>!['equipmentName','branch','retiredAt'].includes(key));
