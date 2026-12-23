# Names stay as they are: the logs that users share (Logs.kt) quote them.
-dontobfuscate

# Called from native code by name: ONNX Runtime, Python (Chaquopy)
-keep class ai.onnxruntime.** { *; }
-keep class com.chaquo.python.** { *; }

# Called from Python by name (python/onnxruntime, tvf/js.py)
-keep class org.tinyvoca.fast.PyOrt { *; }
-keep class org.tinyvoca.fast.JsFrontEnd { *; }
