import {z} from 'zod';
import {MIN_ACCOUNT_PASSWORD} from '../shared/account-policy.js';

export const newAccountPassword=z.string()
 .min(MIN_ACCOUNT_PASSWORD,`La contraseña debe tener al menos ${MIN_ACCOUNT_PASSWORD} caracteres.`)
 .max(256);
