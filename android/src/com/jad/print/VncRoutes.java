package com.jad.print;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;
final class VncRoutes {
 interface Probe{boolean test(String ip,int port)throws Exception;}
 static String choose(List<String> ips,int port)throws Exception{return choose(ips,port,(ip,p)->{try(Socket socket=new Socket()){socket.connect(new InetSocketAddress(ip,p),700);return true;}});}
 static String choose(List<String> ips,int port,Probe probe)throws Exception{
  if(ips.isEmpty()||ips.size()>8||(port!=5900&&port!=21118))throw new Exception("Destino de soporte inválido.");
  for(String ip:ips){if(!ip.matches("(?:[0-9]{1,3}\\.){3}[0-9]{1,3}"))throw new Exception("Dirección de soporte inválida.");for(String octet:ip.split("\\."))if(Integer.parseInt(octet)>255)throw new Exception("Dirección de soporte inválida.");}
  ExecutorService pool=Executors.newFixedThreadPool(ips.size());CompletionService<String> replies=new ExecutorCompletionService<>(pool);
  try{for(String ip:ips)replies.submit(()->{try{return probe.test(ip,port)?ip+":"+port:null;}catch(Exception ignored){return null;}});for(int n=0;n<ips.size();n++){String value=replies.take().get();if(value!=null)return value;}}finally{pool.shutdownNow();}
  throw new Exception("No se llegó al equipo por LAN/VPN. Comprueba que su componente de soporte esté activo.");
 }
}
