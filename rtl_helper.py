try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_RTL = True
except ImportError:
    HAS_RTL = False

def rtl(value):    
    value = str(value)
    return arabic_reshaper.reshape(value) if HAS_RTL else value