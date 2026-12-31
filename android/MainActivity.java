package io.opendeck.usb;

import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.net.LocalServerSocket;
import android.net.LocalSocket;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import android.text.TextUtils;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import org.json.*;
import java.io.*;
import java.util.concurrent.*;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {
    private static final int LIME=0xffc3f676, BG=0xff121417, WHITE=0xfff1f3f5;
    private FrameLayout root;
    private Typeface symbols,nerdSymbols;
    private volatile Session current;
    private final ExecutorService writes=Executors.newSingleThreadExecutor();
    private int dp(float x){return Math.round(x*getResources().getDisplayMetrics().density);}
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        nerdSymbols=Typeface.createFromAsset(getAssets(),"symbols.ttf");
        symbols=Typeface.createFromAsset(getAssets(),"lucide.ttf");
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if(android.os.Build.VERSION.SDK_INT<30){
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
            getWindow().getDecorView().setOnSystemUiVisibilityChangeListener(flags->{
                int hidden=View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION;
                if((flags&hidden)!=hidden)scheduleHide(1500);
            });
        }
        root=new FrameLayout(this);
        if(android.os.Build.VERSION.SDK_INT>=29){
            getWindow().getDecorView().setForceDarkAllowed(false);
            root.setForceDarkAllowed(false);
        }
        root.setBackgroundColor(BG);
        root.setOnApplyWindowInsetsListener((v,i)->{
            if(android.os.Build.VERSION.SDK_INT>=30 &&
                (i.isVisible(WindowInsets.Type.statusBars()) || i.isVisible(WindowInsets.Type.navigationBars())))scheduleHide(1500);
            if(android.os.Build.VERSION.SDK_INT>=28 && i.getDisplayCutout()!=null){
                DisplayCutout c=i.getDisplayCutout();
                v.setPadding(c.getSafeInsetLeft(),c.getSafeInsetTop(),c.getSafeInsetRight(),c.getSafeInsetBottom());
            }else v.setPadding(0,0,0,0);
            return i;
        });
        setContentView(root);hideBars();
        open(getIntent());
    }
    private final Runnable rehide=()->{
        if(hasWindowFocus()&&!isFinishing())hideBars();
    };
    private void hideBars(){
        Window window=getWindow();
        View decor=window.getDecorView();
        if(android.os.Build.VERSION.SDK_INT>=30){
            window.setDecorFitsSystemWindows(false);
            WindowInsetsController c=window.getInsetsController();
            if(c!=null){
                c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                c.hide(WindowInsets.Type.systemBars());
            }
        }else{
            decor.setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                |View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                |View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_FULLSCREEN
                |View.SYSTEM_UI_FLAG_HIDE_NAVIGATION);
        }
    }
    private void scheduleHide(int delay){
        View decor=getWindow().getDecorView();
        decor.removeCallbacks(rehide);
        decor.postDelayed(rehide,delay);
    }
    @Override protected void onResume(){
        super.onResume();hideBars();scheduleHide(450);
    }
    @Override protected void onPause(){
        getWindow().getDecorView().removeCallbacks(rehide);super.onPause();
    }
    @Override public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(focused){hideBars();scheduleHide(450);}
    }
    @Override public void onConfigurationChanged(android.content.res.Configuration config){
        super.onConfigurationChanged(config);hideBars();scheduleHide(350);
    }
    @Override protected void onNewIntent(Intent i){
        super.onNewIntent(i);hideBars();scheduleHide(450);
        if(i.hasExtra("session")){setIntent(i);open(i);}
    }
    private void open(Intent intent){
        if(current!=null)current.close();
        current=null;
        String token=intent.getStringExtra("session");
        if(token==null || !token.matches("[0-9a-f]{48}")){waiting("Ready for USB");return;}
        waiting("Connecting…");
        Session s=new Session(token);
        current=s;
        new Thread(s,"OpenDeck USB").start();
    }
    private TextView text(String value,int sp,int color,boolean bold){
        TextView t=new TextView(this);
        t.setText(value);t.setTextColor(color);t.setTextSize(sp);
        t.setTypeface(Typeface.create("sans-serif-medium",bold?Typeface.BOLD:Typeface.NORMAL));
        t.setGravity(Gravity.CENTER);t.setSingleLine(true);t.setEllipsize(TextUtils.TruncateAt.END);
        t.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        return t;
    }
    private void waiting(String title){
        deck=null;photos.clear();root.removeAllViews();
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);box.setGravity(Gravity.CENTER);
        ImageView mark=new ImageView(this);mark.setImageResource(io.opendeck.usb.R.drawable.icon);
        box.addView(mark,dp(48),dp(48));
        TextView brand=text("OpenDeck",24,WHITE,true);brand.setPadding(0,dp(12),0,dp(6));box.addView(brand);
        box.addView(text(title,15,LIME,false));
        TextView help=text("Connect a USB cable and choose Connect USB on your computer",14,0xffa5abb4,false);
        help.setSingleLine(false);help.setPadding(dp(18),dp(14),dp(18),0);box.addView(help);
        root.addView(box);
    }
    private final java.util.Map<String, Bitmap> photos=new java.util.HashMap<>();
    private Deck deck;
    private class Tile {
        RectF rect;
        String id,glyph,label,image;
        int color,bg;
        float radius,size,gx,gy,zoom,px,py;
        boolean active,show,enabled,toggle,nerd;
        Tile(JSONObject a)throws JSONException{
            int x=a.getInt("x"),y=a.getInt("y");
            rect=new RectF(x,y,x+a.getInt("w"),y+a.getInt("h"));
            nerd=a.optBoolean("nerd",false);
            id=a.getString("id");glyph=a.getString("glyph");label=a.getString("label");image=a.getString("photo");
            color=Color.parseColor(a.getString("color"));bg=Color.parseColor(a.getString("bg"));
            radius=a.getInt("radius");size=a.getInt("size");gx=a.getInt("gx");gy=a.getInt("gy");
            zoom=a.getInt("zoom")/100f;px=a.getInt("px");py=a.getInt("py");
            active=a.getBoolean("active");show=a.getBoolean("show");enabled=a.getBoolean("enabled");toggle=a.getBoolean("toggle");
        }
    }
    private class Deck extends View {
        Session owner;
        int rev;
        final java.util.ArrayList<Tile> keys=new java.util.ArrayList<>();
        float x,y,homeX,homeY,downX,downY,originX,originY;
        boolean first=true,moving=false;
        int slop=ViewConfiguration.get(MainActivity.this).getScaledTouchSlop();
        Tile pressed;
        Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
        Path path=new Path();
        Rect bounds=new Rect();
        Typeface face=Typeface.create("sans-serif-medium",Typeface.NORMAL);
        Deck(Session s){super(MainActivity.this);owner=s;setBackgroundColor(0xff181c21);setClickable(true);
            if(android.os.Build.VERSION.SDK_INT>=29)setForceDarkAllowed(false);}
        final java.util.Map<Integer,BitmapShader> fills=new java.util.HashMap<>();
        void fillColor(int color){
            BitmapShader shader=fills.get(color);
            if(shader==null){
                Bitmap bitmap=Bitmap.createBitmap(2,2,Bitmap.Config.ARGB_8888);
                bitmap.eraseColor(color);
                shader=new BitmapShader(bitmap,Shader.TileMode.CLAMP,Shader.TileMode.CLAMP);
                if(fills.size()>256)fills.clear();
                fills.put(color,shader);
            }
            paint.setAlpha(255);paint.setShader(shader);
        }
        void load(JSONObject data)throws JSONException{
            rev=data.getInt("rev");
            JSONArray h=data.getJSONArray("home");
            homeX=h.getInt(0);homeY=h.getInt(1);
            if(first){x=homeX;y=homeY;first=false;}
            keys.clear();
            JSONArray list=data.getJSONArray("buttons");
            for(int i=0;i<list.length();i++)keys.add(new Tile(list.getJSONObject(i)));
            updateLimits();
        }
        @Override protected void onSizeChanged(int w,int h,int ow,int oh){
            super.onSizeChanged(w,h,ow,oh);
            updateLimits();
            if(w>0 && h>0)owner.report("width",w,"height",h);
        }
        float scale(){return Math.max(.001f,getHeight()/1000f);}
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);
            float k=scale();
            c.save();c.scale(k,k);c.translate(-x,-y);
            float ww=getWidth()/k;
            paint.setStyle(Paint.Style.FILL);paint.setColor(0xff2c323b);
            for(float i=(float)Math.floor(x/90)*90;i<x+ww;i+=90)
                for(float j=(float)Math.floor(y/90)*90;j<y+1000;j+=90)c.drawCircle(i,j,2,paint);
            for(Tile a:keys){
                RectF r=a.rect;
                if(!r.intersects(x,y,x+ww,y+1000))continue;
                float cx=r.centerX(),cy=r.centerY(),rad=Math.min(a.radius,Math.min(r.width(),r.height())/2);
                path.reset();path.addRoundRect(r,rad,rad,Path.Direction.CW);
                c.save();c.clipPath(path);
                paint.setStyle(Paint.Style.FILL);fillColor(a.bg);c.drawRect(r,paint);paint.setShader(null);
                Bitmap photo=photos.get(a.image);
                if(photo!=null){
                    float ratio=Math.max(r.width()/photo.getWidth(),r.height()/photo.getHeight())*a.zoom;
                    float hw=ratio*photo.getWidth()/2,hh=ratio*photo.getHeight()/2;
                    c.drawBitmap(photo,null,new RectF(cx+a.px-hw,cy+a.py-hh,cx+a.px+hw,cy+a.py+hh),paint);
                }
                if(a.active){paint.setColor((a.color&0xffffff)|0x2d000000);c.drawRect(r,paint);}
                if(a.show){
                    paint.setTypeface(a.nerd?nerdSymbols:symbols);paint.setTextSize(a.size);paint.setTextAlign(Paint.Align.LEFT);
                    paint.getTextBounds(a.glyph,0,a.glyph.length(),bounds);fillColor(a.color);
                    if(a.nerd){
                        int extent=Math.max(bounds.width(),bounds.height());
                        if(extent>0)paint.setTextSize(a.size*a.size/extent);
                        paint.getTextBounds(a.glyph,0,a.glyph.length(),bounds);
                    }
                    c.drawText(a.glyph,cx+a.gx-bounds.exactCenterX(),cy+a.gy-bounds.exactCenterY(),paint);paint.setShader(null);
                }
                if(!a.label.isEmpty()){
                    paint.setTextAlign(Paint.Align.CENTER);paint.setTypeface(face);paint.setTextSize(Math.min(34,r.height()*.16f));
                    String txt=a.label;
                    if(paint.measureText(txt)>r.width()-14)txt=txt.substring(0,paint.breakText(txt,true,Math.max(0,r.width()-14-paint.measureText("…")),null))+"…";
                    float baseline=r.top+r.height()*.82f-(paint.ascent()+paint.descent())/2;
                    paint.setColor(Color.BLACK);c.drawText(txt,cx,baseline+2,paint);
                    paint.setColor(WHITE);c.drawText(txt,cx,baseline,paint);
                }
                if(a.toggle){paint.setColor(a.active?a.color:0xff808792);c.drawCircle(r.right-32,r.top+32,10,paint);}
                if(!a.enabled || pressed==a){
                    paint.setColor(a.enabled?0x1dffffff:0x77000000);c.drawRect(r,paint);
                }
                c.restore();
                paint.setStyle(Paint.Style.STROKE);paint.setColor(a.active?a.color:0xff41474d);
                paint.setStrokeWidth(a.active?5:2);c.drawPath(path,paint);
            }
            c.restore();
            if(keys.isEmpty()){
                paint.setStyle(Paint.Style.FILL);paint.setColor(WHITE);paint.setTextSize(dp(15));paint.setTypeface(face);paint.setTextAlign(Paint.Align.CENTER);
                c.drawText("Add a key on your computer",getWidth()/2f,getHeight()/2f,paint);
            }
        }
        float leftLimit,rightLimit,topLimit,bottomLimit;
        final OverScroller scroller=new OverScroller(MainActivity.this);
        VelocityTracker tracker;
        boolean multi=false;
        boolean reportOnFinish=false;
        long lastSent=0;
        void updateLimits(){
            if(getHeight()==0 || getWidth()==0)return;
            float ww=getWidth()/scale();
            float l=Float.MAX_VALUE,t=l,r=-l,b=-l;
            for(Tile a:keys){
                l=Math.min(l,a.rect.left);t=Math.min(t,a.rect.top);
                r=Math.max(r,a.rect.right);b=Math.max(b,a.rect.bottom);
            }
            if(keys.isEmpty()){leftLimit=rightLimit=topLimit=bottomLimit=0;}
            else {
                if(r-l<=ww) leftLimit=rightLimit=Math.round(Math.max(r-ww,Math.min(l,homeX)));
                else {leftLimit=l-20;rightLimit=Math.round(r-ww+20);}
                if(b-t<=1000) topLimit=bottomLimit=Math.round(Math.max(b-1000,Math.min(t,homeY)));
                else {topLimit=t-20;bottomLimit=b-1000+20;}
            }
            place(x,y);
        }
        void reportPosition(){owner.report("x",Math.round(x),"y",Math.round(y));}
        void place(float nx,float ny){
            x=Math.max(leftLimit,Math.min(rightLimit,nx));
            y=Math.max(topLimit,Math.min(bottomLimit,ny));
            postInvalidateOnAnimation();
        }
        void moveTo(float nx,float ny){
            scroller.forceFinished(true);
            reportOnFinish=false;
            place(nx,ny);
        }
        void smoothHome(){
            scroller.forceFinished(true);
            scroller.startScroll(Math.round(x),Math.round(y),Math.round(homeX-x),Math.round(homeY-y),260);
            reportOnFinish=true;postInvalidateOnAnimation();
        }
        void publish(boolean force){
            long now=android.os.SystemClock.uptimeMillis();
            if(force||now-lastSent>=40){lastSent=now;reportPosition();}
        }
        @Override public void computeScroll(){
            if(scroller.computeScrollOffset()){
                place(scroller.getCurrX(),scroller.getCurrY());
                if(reportOnFinish)publish(false);
            }
            if(scroller.isFinished()&&reportOnFinish){
                reportOnFinish=false;publish(true);
            }
        }
        void releaseTracker(){
            if(tracker!=null){tracker.recycle();tracker=null;}
        }
        @Override public boolean onTouchEvent(MotionEvent e){
            int event=e.getActionMasked();
            if(event==MotionEvent.ACTION_DOWN){
                boolean stopping=!scroller.isFinished();
                scroller.forceFinished(true);reportOnFinish=false;
                releaseTracker();tracker=VelocityTracker.obtain();tracker.addMovement(e);
                downX=e.getX();downY=e.getY();originX=x;originY=y;multi=false;moving=stopping;pressed=null;
                if(!stopping)for(Tile a:keys)
                    if(a.enabled&&a.rect.contains(x+downX/scale(),y+downY/scale()))pressed=a;
                invalidate();return true;
            }
            if(event==MotionEvent.ACTION_POINTER_DOWN){
                multi=true;pressed=null;releaseTracker();smoothHome();return true;
            }
            if(event==MotionEvent.ACTION_CANCEL){
                pressed=null;releaseTracker();publish(true);invalidate();return true;
            }
            if(multi||tracker==null)return true;
            tracker.addMovement(e);
            if(event==MotionEvent.ACTION_MOVE || event==MotionEvent.ACTION_UP){
                float dx=e.getX()-downX,dy=e.getY()-downY;
                if(dx*dx+dy*dy>slop*slop)moving=true;
                if(moving){
                    pressed=null;
                    place(originX-dx/scale(),originY-dy/scale());
                    publish(false);
                }
                if(event==MotionEvent.ACTION_UP){
                    if(moving){
                        tracker.computeCurrentVelocity(1000,4500*scale());
                        int vx=Math.round(-tracker.getXVelocity()/scale()),vy=Math.round(-tracker.getYVelocity()/scale());
                        if(Math.abs(vx)<120 || leftLimit==rightLimit)vx=0;
                        if(Math.abs(vy)<120 || topLimit==bottomLimit)vy=0;
                        if(vx!=0||vy!=0){
                            scroller.fling(Math.round(x),Math.round(y),vx,vy,(int)leftLimit,(int)rightLimit,(int)topLimit,(int)bottomLimit);
                            reportOnFinish=true;postInvalidateOnAnimation();
                        }else publish(true);
                    }else if(pressed!=null && owner==current && keys.contains(pressed)){
                        final String id=pressed.id;final int version=rev;
                        performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
                        writes.execute(()->owner.tap(id,version));
                    }
                    releaseTracker();pressed=null;invalidate();
                }
            }
            return true;
        }
    }
    private class Session implements Runnable{
        final String token;
        volatile LocalServerSocket server;
        volatile LocalSocket conn;
        volatile OutputStream out;
        volatile boolean closed=false;

        Session(String t){token=t;}
        void report(String k,int x,String l,int y){
            writes.execute(()->{
                if(closed||out==null)return;
                try{
                    JSONObject o=new JSONObject();o.put(k,x);o.put(l,y);
                    out.write((o.toString()+"\n").getBytes(StandardCharsets.UTF_8));out.flush();
                }catch(Exception e){close();}
            });
        }
        void tap(String id,int rev){
            if(closed||out==null)return;
            try{
                JSONObject o=new JSONObject();o.put("id",id);o.put("rev",rev);
                out.write((o.toString()+"\n").getBytes(StandardCharsets.UTF_8));out.flush();
            }catch(Exception e){close();}
        }
        void close(){
            closed=true;
            try{if(conn!=null)conn.shutdownInput();}catch(Exception ignored){}
            try{if(conn!=null)conn.close();}catch(Exception ignored){}
            try{if(server!=null)server.close();}catch(Exception ignored){}
        }
        @Override public void run(){
            try{
                server=new LocalServerSocket("opendeck."+token.substring(0,16));
                if(closed)return;
                conn=server.accept();
                if(closed)return;
                int uid=conn.getPeerCredentials().getUid();
                if(uid!=2000 && uid!=0)return;
                out=conn.getOutputStream();
                out.write((token+"\n").getBytes(StandardCharsets.US_ASCII));out.flush();
                BufferedReader in=new BufferedReader(new InputStreamReader(conn.getInputStream(),StandardCharsets.UTF_8));
                String line;
                while(!closed && (line=in.readLine())!=null){
                    if(line.length()>4600000)break;
                    JSONObject o=new JSONObject(line);
                    String type=o.optString("type");
                    if("photo".equals(type)){
                        byte[] raw=android.util.Base64.decode(o.getString("data"),android.util.Base64.DEFAULT);
                        Bitmap image=BitmapFactory.decodeByteArray(raw,0,raw.length);
                        String name=o.getString("name");
                        root.post(()->{if(current==this && image!=null){photos.put(name,image);if(deck!=null)deck.invalidate();}});
                    }else root.post(()->{
                        if(current!=this||closed)return;
                        try{
                            if("layout".equals(type)){
                                if(deck==null || deck.owner!=this){
                                    root.removeAllViews();deck=new Deck(this);root.addView(deck);
                                }
                                deck.load(o);
                            }else if("pan".equals(type)&&deck!=null){
                                deck.moveTo(o.getInt("x"),o.getInt("y"));
                            }
                        }catch(Exception e){close();}
                    });
                }
            }catch(Exception ignored){}
            finally{
                close();
                root.post(()->{if(current==this){current=null;waiting("USB disconnected");}});
            }
        }
    }
    @Override protected void onDestroy(){
        Session s=current;current=null;
        if(s!=null)s.close();
        writes.shutdownNow();
        super.onDestroy();
    }
}
