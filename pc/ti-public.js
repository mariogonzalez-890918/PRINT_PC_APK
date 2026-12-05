'use strict';
for(const time of document.querySelectorAll('time[datetime]'))time.textContent=new Date(time.dateTime).toLocaleString('es-MX');
