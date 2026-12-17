package app.wordlens.camera;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;
import java.util.Arrays;

/** The only web content is the bundled local app. No network permission. */
public final class MainActivity extends Activity {
    private static final String ORIGIN = "https://wordlens.invalid/";
    private static final int CAMERA = 11, OPEN = 12, SAVE = 13;
    private WebView web;
    private PermissionRequest pendingCamera;
    private ValueCallback<Uri[]> pendingFile;
    private byte[] pendingBytes;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(16, 17, 22));
        setContentView(web);
        if (android.os.Build.VERSION.SDK_INT >= 35) {
            web.setOnApplyWindowInsetsListener((view, insets) -> {
                android.graphics.Insets b = insets.getInsets(WindowInsets.Type.systemBars()
                    | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                view.setPadding(b.left,b.top,b.right,b.bottom);
                return WindowInsets.CONSUMED;
            });
            web.requestApplyInsets();
        }
        WebSettings prefs = web.getSettings();
        prefs.setJavaScriptEnabled(true);
        prefs.setDomStorageEnabled(true);
        prefs.setMediaPlaybackRequiresUserGesture(false);
        prefs.setAllowFileAccess(false);
        prefs.setAllowContentAccess(true);
        prefs.setBlockNetworkLoads(true);
        web.addJavascriptInterface(new ExportBridge(), "WordLensNative");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView w, WebResourceRequest r) {
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest r) {
                if (!"https".equals(r.getOrigin().getScheme()) ||
                    !"wordlens.invalid".equals(r.getOrigin().getHost()) ||
                    !Arrays.asList(r.getResources()).contains(PermissionRequest.RESOURCE_VIDEO_CAPTURE)) {
                    r.deny();
                    return;
                }
                if (checkSelfPermission(Manifest.permission.CAMERA)==PackageManager.PERMISSION_GRANTED) {
                    r.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
                } else if (pendingCamera==null) {
                    pendingCamera=r;
                    requestPermissions(new String[]{Manifest.permission.CAMERA}, CAMERA);
                } else r.deny();
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest r) {
                if (pendingCamera==r) pendingCamera=null;
            }
            @Override public boolean onShowFileChooser(WebView w, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (pendingFile!=null) pendingFile.onReceiveValue(null);
                pendingFile=cb;
                Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE);
                String types=Arrays.toString(params.getAcceptTypes());
                i.setType(types.contains("image") ? "image/*" : "text/*");
                try {startActivityForResult(i,OPEN);}
                catch(Exception e){pendingFile=null;cb.onReceiveValue(null);}
                return true;
            }
        });
        try (InputStream is=getAssets().open("WordLens.html");
             ByteArrayOutputStream data=new ByteArrayOutputStream()) {
            byte[] buf=new byte[16384];
            for(int n;(n=is.read(buf))!=-1;)data.write(buf,0,n);
            web.loadDataWithBaseURL(ORIGIN,data.toString("UTF-8"),"text/html","UTF-8",null);
        } catch(IOException e){toast("WordLens could not load.");}
    }

    @Override public void onRequestPermissionsResult(int code,String[] perms,int[] results){
        super.onRequestPermissionsResult(code,perms,results);
        if(code==CAMERA && pendingCamera!=null){
            PermissionRequest r=pendingCamera;
            pendingCamera=null;
            if(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED)
                r.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
            else r.deny();
        }
    }

    public final class ExportBridge {
        @JavascriptInterface public void save(String name,String encoded){
            if(name==null || !name.matches("WordLens-[0-9]+[.](png|json)") ||
               encoded==null || encoded.length()>24000000) return;
            final byte[] bytes;
            try {bytes=Base64.decode(encoded,Base64.DEFAULT);}
            catch(IllegalArgumentException ex){return;}
            runOnUiThread(()->{
                if(pendingBytes!=null || isFinishing())return;
                pendingBytes=bytes;
                Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType(name.endsWith("png")?"image/png":"application/json")
                    .putExtra(Intent.EXTRA_TITLE,name);
                try{startActivityForResult(i,SAVE);}
                catch(Exception e){pendingBytes=null;toast("Document picker unavailable");}
            });
        }
    }

    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        Uri uri=result==RESULT_OK&&data!=null?data.getData():null;
        if(request==OPEN && pendingFile!=null){
            pendingFile.onReceiveValue(uri==null?null:new Uri[]{uri});
            pendingFile=null;
        }else if(request==SAVE && pendingBytes!=null){
            byte[] bytes=pendingBytes;
            pendingBytes=null;
            if(uri!=null)new Thread(()->{
                try(OutputStream out=getContentResolver().openOutputStream(uri,"w")){
                    if(out==null)throw new IOException();
                    out.write(bytes);out.flush();
                    toast("Saved");
                }catch(Exception e){toast("Could not save this file");}
            }).start();
        }
    }

    private void toast(String msg){runOnUiThread(()->Toast.makeText(this,msg,Toast.LENGTH_SHORT).show());}

    @Override public void onBackPressed(){
        web.evaluateJavascript("window.backAction ? backAction() : false",
            response->{if(!"true".equals(response))finish();});
    }
    @Override protected void onStop(){
        if(pendingCamera==null)web.evaluateJavascript("if(window.sleepLens) sleepLens()",null);
        web.onPause();
        super.onStop();
    }
    @Override protected void onStart(){super.onStart();if(web!=null)web.onResume();}
    @Override protected void onDestroy(){
        if(pendingFile!=null)pendingFile.onReceiveValue(null);
        web.removeJavascriptInterface("WordLensNative");web.destroy();super.onDestroy();
    }
}
