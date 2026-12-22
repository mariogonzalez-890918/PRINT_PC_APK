package android.util;
import java.io.*;
import java.nio.file.*;
/** Host filesystem fixture, not a test of Android's AtomicFile implementation. */
public final class AtomicFile {
    private final File file,temp;
    public AtomicFile(File file){this.file=file;this.temp=new File(file+".new");}
    public FileInputStream openRead()throws FileNotFoundException{return new FileInputStream(file);}
    public FileOutputStream startWrite()throws IOException{file.getParentFile().mkdirs();return new FileOutputStream(temp);}
    public void finishWrite(FileOutputStream out)throws IOException{out.getFD().sync();out.close();Files.move(temp.toPath(),file.toPath(),StandardCopyOption.REPLACE_EXISTING);}
    public void failWrite(FileOutputStream out){try{out.close();}catch(Exception ignored){}temp.delete();}
}
