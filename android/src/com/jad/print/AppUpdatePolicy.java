package com.jad.print;
import java.net.URI;
import java.util.regex.*;
final class AppUpdatePolicy {
 static final String REPO="mariogonzalez-890918/PRINT_PC_APK";
 static int compare(String a,String b){if(!a.matches("[0-9]+\\.[0-9]+\\.[0-9]+")||!b.matches("[0-9]+\\.[0-9]+\\.[0-9]+"))throw new IllegalArgumentException("Versión no válida");String[] x=a.split("\\."),y=b.split("\\.");for(int i=0;i<3;i++){int n=Integer.compare(Integer.parseInt(x[i]),Integer.parseInt(y[i]));if(n!=0)return n;}return 0;}
 static String validate(String tag,String name,String url,long size,String digest){Matcher m=Pattern.compile("PRINTER-TAB-Android-([0-9]+\\.[0-9]+\\.[0-9]+)\\.apk").matcher(name);if(!tag.matches("v[0-9]+\\.[0-9]+\\.[0-9]+")||!m.matches()||size<1||size>100L*1024*1024||!digest.matches("sha256:[0-9a-f]{64}"))throw new IllegalArgumentException("APK oficial incompleta");String expected="https://github.com/"+REPO+"/releases/download/"+tag+"/"+name;if(!expected.equals(url))throw new IllegalArgumentException("Origen de APK no autorizado");return m.group(1);}
 static boolean redirect(String url){try{URI u=new URI(url);String h=u.getHost();return "https".equals(u.getScheme())&&u.getRawUserInfo()==null&&(u.getPort()==-1||u.getPort()==443)&&("github.com".equals(h)||"release-assets.githubusercontent.com".equals(h)||"objects.githubusercontent.com".equals(h));}catch(Exception e){return false;}}
}
