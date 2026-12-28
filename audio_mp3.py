"""Motor de audio y lista de reproducción, independientes de GTK."""
from pathlib import Path

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst


class Reproductor:
    def __init__(self):
        Gst.init(None)
        self.motor = Gst.ElementFactory.make("playbin", "audio")
        if self.motor is None:
            raise RuntimeError("Falta playbin. Instala gstreamer1.0-plugins-base.")
        self.motor.set_property("video-sink", Gst.ElementFactory.make("fakesink"))
        self.bus = self.motor.get_bus()
        self.bus.add_signal_watch()
        self.bus.connect("message", self._mensaje)
        self.archivos = []
        self.indice = 0
        self.estado = Gst.State.NULL
        self.al_cambiar = lambda: None
        self.al_error = lambda texto: None

    @property
    def reproduciendo(self):
        return self.estado == Gst.State.PLAYING

    def seleccionar(self, rutas):
        archivos = [Path(ruta).absolute() for ruta in rutas]
        if archivos:
            self.archivos = archivos
            self.cargar(0)

    def cargar(self, indice):
        if not 0 <= indice < len(self.archivos):
            return
        self.motor.set_state(Gst.State.NULL)
        self.indice = indice
        self.motor.set_property("uri", self.archivos[indice].as_uri())
        self._cambiar_estado(Gst.State.PLAYING)

    def anterior(self):
        self.cargar(self.indice - 1)

    def siguiente(self):
        self.cargar(self.indice + 1)

    def _cambiar_estado(self, estado):
        self.estado = estado
        self.motor.set_state(estado)
        self.al_cambiar()

    def alternar(self):
        if self.archivos:
            self._cambiar_estado(Gst.State.PAUSED if self.reproduciendo else Gst.State.PLAYING)

    def detener(self):
        self._cambiar_estado(Gst.State.NULL)

    def ajustar_volumen(self, porcentaje):
        self.motor.set_property("volume", max(0, min(100, porcentaje)) / 100)

    def progreso(self):
        if self.estado != Gst.State.NULL:
            ok, total = self.motor.query_duration(Gst.Format.TIME)
            valido, pos = self.motor.query_position(Gst.Format.TIME)
            if ok and valido and total > 0 and pos >= 0:
                return pos / Gst.SECOND, total / Gst.SECOND
        return 0, 0

    def buscar(self, segundos):
        _, total = self.progreso()
        if total:
            destino = int(max(0, min(segundos, total)) * Gst.SECOND)
            self.motor.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, destino)

    def _mensaje(self, bus, mensaje):
        if mensaje.type == Gst.MessageType.EOS:
            if self.indice + 1 < len(self.archivos):
                self.siguiente()
            else:
                self.detener()
        elif mensaje.type == Gst.MessageType.ERROR:
            error, _ = mensaje.parse_error()
            self.detener()
            self.al_error(error.message)

    def cerrar(self):
        self.bus.remove_signal_watch()
        self.motor.set_state(Gst.State.NULL)
