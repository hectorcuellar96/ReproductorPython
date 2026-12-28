"""Ventana y controles del reproductor."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, Pango


def tiempo(segundos):
    minutos, resto = divmod(int(segundos), 60)
    return f"{minutos}:{resto:02d}"


class Ventana(Gtk.Window):
    def __init__(self, audio):
        super().__init__(title="Mi reproductor MP3")
        self.set_default_size(460, 250)
        self.set_border_width(20)
        self.connect("destroy", self.cerrar)

        self.audio = audio
        audio.al_cambiar = self.refrescar
        audio.al_error = self.mostrar_error

        caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(caja)
        abrir = Gtk.Button(label="Abrir archivos MP3…")
        abrir.connect("clicked", self.abrir)
        caja.add(abrir)
        self.titulo = Gtk.Label(label="Elige una o varias canciones")
        self.titulo.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.titulo.set_max_width_chars(42)
        caja.add(self.titulo)

        self.barra = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.barra.set_draw_value(False)
        self.barra.set_sensitive(False)
        self.barra.connect("change-value", self.buscar)
        caja.add(self.barra)
        self.reloj = Gtk.Label(label="0:00 / 0:00")
        caja.add(self.reloj)

        self.controles = Gtk.Box(spacing=6, homogeneous=True)
        caja.add(self.controles)
        self.controles.set_sensitive(False)
        self.anterior = self.boton("Anterior", lambda _: audio.anterior())
        self.play = self.boton("Reproducir", lambda _: audio.alternar())
        self.boton("Detener", lambda _: audio.detener())
        self.siguiente = self.boton("Siguiente", lambda _: audio.siguiente())

        fila = Gtk.Box(spacing=10)
        fila.add(Gtk.Label(label="Volumen"))
        self.volumen = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.volumen.set_hexpand(True)
        self.volumen.set_value_pos(Gtk.PositionType.RIGHT)
        self.volumen.connect("value-changed", lambda escala: audio.ajustar_volumen(escala.get_value()))
        self.volumen.set_value(65)
        fila.add(self.volumen)
        caja.add(fila)
        self.temporizador = GLib.timeout_add(250, self.actualizar)

    def boton(self, texto, accion):
        boton = Gtk.Button(label=texto)
        boton.connect("clicked", accion)
        self.controles.add(boton)
        return boton

    def abrir(self, _):
        dialogo = Gtk.FileChooserDialog(title="Selecciona tus canciones",
                                        transient_for=self, action=Gtk.FileChooserAction.OPEN)
        dialogo.add_buttons("Cancelar", Gtk.ResponseType.CANCEL,
                            "Abrir", Gtk.ResponseType.OK)
        dialogo.set_select_multiple(True)
        filtro = Gtk.FileFilter()
        filtro.set_name("Audio MP3")
        filtro.add_pattern("*.[mM][pP]3")
        dialogo.add_filter(filtro)
        if dialogo.run() == Gtk.ResponseType.OK:
            self.audio.seleccionar(dialogo.get_filenames())
        dialogo.destroy()

    def refrescar(self):
        audio = self.audio
        cantidad = len(audio.archivos)
        if cantidad:
            archivo = audio.archivos[audio.indice]
            self.titulo.set_text(f"{audio.indice + 1} de {cantidad}  ·  {archivo.stem}")
            self.titulo.set_tooltip_text(str(archivo))
        self.controles.set_sensitive(bool(cantidad))
        self.anterior.set_sensitive(audio.indice > 0)
        self.siguiente.set_sensitive(audio.indice + 1 < cantidad)
        self.play.set_label("Pausar" if audio.reproduciendo else "Reproducir")
        self.actualizar()

    def buscar(self, escala, tipo, segundos):
        self.audio.buscar(segundos)
        return False

    def actualizar(self):
        actual, duracion = self.audio.progreso()
        self.barra.set_sensitive(duracion > 0)
        if duracion and duracion != self.barra.get_adjustment().get_upper():
            self.barra.set_range(0, duracion)
        self.barra.set_value(actual)
        texto = f"{tiempo(actual)} / {tiempo(duracion)}"
        if texto != self.reloj.get_text():
            self.reloj.set_text(texto)
        return True

    def mostrar_error(self, texto):
        aviso = Gtk.MessageDialog(transient_for=self, modal=True,
                                  message_type=Gtk.MessageType.ERROR,
                                  buttons=Gtk.ButtonsType.CLOSE,
                                  text="No se pudo reproducir el archivo")
        aviso.format_secondary_text(texto)
        aviso.run()
        aviso.destroy()

    def cerrar(self, _):
        GLib.source_remove(self.temporizador)
        Gtk.main_quit()
