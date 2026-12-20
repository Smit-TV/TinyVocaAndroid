"""Tiny Voca Fast for Android: stands in for espeakng-loader. The eSpeak NG library (1.52.0, built for
Android) is one of the app's native libraries and its data is unpacked from the APK's assets; the app
sets TVF_ESPEAK_LIB and TVF_ESPEAK_DATA before Python first needs them."""
import ctypes
import os


def get_library_path():
    return os.environ["TVF_ESPEAK_LIB"]


def get_data_path():
    return os.environ["TVF_ESPEAK_DATA"]


def load_library():
    return ctypes.CDLL(get_library_path())


def make_library_available():
    pass
