"""Send a click to the specified Happ X11 window without moving the Deck cursor."""
import ctypes as ct
import time
import subprocess


class ButtonEvent(ct.Structure):
    _fields_ = [
        ("type", ct.c_int), ("serial", ct.c_ulong), ("send_event", ct.c_int),
        ("display", ct.c_void_p), ("window", ct.c_ulong), ("root", ct.c_ulong),
        ("subwindow", ct.c_ulong), ("time", ct.c_ulong), ("x", ct.c_int),
        ("y", ct.c_int), ("x_root", ct.c_int), ("y_root", ct.c_int),
        ("state", ct.c_uint), ("button", ct.c_uint), ("same_screen", ct.c_int),
    ]


def click(window, x, y):
    lib = ct.CDLL("libX11.so.6")
    lib.XOpenDisplay.restype = ct.c_void_p
    display = ct.c_void_p(lib.XOpenDisplay(None))
    if not display:
        raise ValueError("Нет связи с экраном Steam Deck.")
    try:
        lib.XDefaultRootWindow.restype = ct.c_ulong
        root = lib.XDefaultRootWindow(display)
        root_x,root_y,child=ct.c_int(),ct.c_int(),ct.c_ulong()
        if not lib.XTranslateCoordinates(display,ct.c_ulong(window),ct.c_ulong(root),x,y,
                                         ct.byref(root_x),ct.byref(root_y),ct.byref(child)):
            raise ValueError("Не удалось определить положение окна Happ.")
        stamp=int(time.monotonic()*1000)&0xffffffff
        # XSendEvent uses an XEvent union, padded to 24 longs by Xlib.
        for event_type, mask, state in [(6, 64, 0), (4, 4, 0), (5, 8, 256)]:
            storage = (ct.c_long * 24)()
            event = ButtonEvent.from_buffer(storage)
            event.type, event.display, event.window = event_type, display, window
            event.root, event.send_event, event.same_screen = root, 1, 1
            event.time = stamp
            event.x, event.x_root, event.y, event.y_root = x, root_x.value, y, root_y.value
            event.state, event.button = state, 0 if event_type==6 else 1
            if not lib.XSendEvent(display, ct.c_ulong(window), 0, ct.c_long(mask), ct.byref(storage)):
                raise ValueError("Happ не принял нажатие.")
        lib.XSync(display, 0)
    finally:
        lib.XCloseDisplay(display)


def click_visible(window, x, y):
    """Use an XTest click only when the visible window under the pointer is Happ."""
    lib=ct.CDLL("libX11.so.6")
    lib.XOpenDisplay.restype=ct.c_void_p
    d=ct.c_void_p(lib.XOpenDisplay(None))
    if not d: return False
    lib.XDefaultRootWindow.restype=ct.c_ulong
    root=lib.XDefaultRootWindow(d)
    def pointer(w):
        r,c=ct.c_ulong(),ct.c_ulong()
        rx,ry,wx,wy=(ct.c_int() for _ in range(4))
        mask=ct.c_uint()
        ok=lib.XQueryPointer(d,ct.c_ulong(w),ct.byref(r),ct.byref(c),ct.byref(rx),ct.byref(ry),
                             ct.byref(wx),ct.byref(wy),ct.byref(mask))
        return ok,c.value,rx.value,ry.value,mask.value
    restore=None
    moved=None
    try:
        ok,_,px,py,state=pointer(root)
        if not ok or state & 0x1f00: return False
        restore=(px,py)
        subprocess.run(["xdotool","mousemove","--window",str(window),str(x),str(y)],check=True,timeout=2)
        moved=pointer(root)[2:4]
        time.sleep(.08)
        child=root
        for _ in range(32):
            if child==window:
                subprocess.run(["xdotool","mousemove","--window",str(window),str(x),str(y),"click","1"],check=True,timeout=2)
                time.sleep(.1)
                moved=None
                return True
            ok,child,rx,ry,state=pointer(child)
            if not ok or not child or (rx,ry)!=moved or state & 0x1f00: break
        return False
    finally:
        if moved and pointer(root)[2:4]==moved:
            lib.XWarpPointer(d,0,ct.c_ulong(root),0,0,0,0,*restore)
            lib.XSync(d,0)
        lib.XCloseDisplay(d)
