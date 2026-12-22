package android.content;
import java.io.File;
/** JVM fixture only; Android provides the real implementation in the APK. */
public abstract class Context {
    public static final int MODE_PRIVATE=0;
    public abstract File getFilesDir();
    public abstract SharedPreferences getSharedPreferences(String name,int mode);
}
