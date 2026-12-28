#!/usr/bin/python3
"""Ejecuta con python3 principal.py o python3 principal.py cancion.mp3."""
import sys

from audio_mp3 import Reproductor
from interfaz import Gtk, Ventana


def main():
    if not Gtk.init_check()[0]:
        sys.exit("No se pudo abrir la pantalla. Ejecuta el programa desde el escritorio.")
    audio = Reproductor()
    try:
        ventana = Ventana(audio)
        ventana.show_all()
        audio.seleccionar(sys.argv[1:])
        Gtk.main()
    finally:
        audio.cerrar()


if __name__ == "__main__":
    main()
