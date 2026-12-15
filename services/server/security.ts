import helmet from 'helmet';

export function securityHeaders(env:NodeJS.ProcessEnv=process.env){
 const production=env.NODE_ENV==='production';
 return helmet({
  contentSecurityPolicy:{directives:{defaultSrc:["'self'"],scriptSrc:["'self'"],styleSrc:["'self'","'unsafe-inline'"],imgSrc:["'self'",'data:'],connectSrc:["'self'"],frameAncestors:["'none'"],
   // LAN/ZeroTier serve HTTP. Helmet's default upgrades module/CSS requests to
   // HTTPS on non-loopback IPs, where this HTTP server cannot answer TLS.
   upgradeInsecureRequests:production?[]:null,
  }},
  referrerPolicy:{policy:'no-referrer'},strictTransportSecurity:production?undefined:false,
 });
}
