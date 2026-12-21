# -*- coding: utf-8 -*-
"""
Utilidades visuales de la aplicación móvil (Kivy).

Contenido:
  * instalar_global(): animación de apertura de ventanas emergentes y de pulsación de botones.
  * transicion_mensaje(), pulsar(), aparecer(): transiciones de color y opacidad para mensajes.
  * InterruptorMoneda: componente «C$ ⇄ US$» con desplazamiento animado.
  * RuedaCarga y ejecutar(): indicador giratorio y ejecución de tareas en segundo plano.
  * crear_boton_copiar(): botón «Copiar» con confirmación «Copiado ✓» durante 1,5 segundos.

El módulo no depende de otros archivos de la aplicación. Los glifos «⇄» y «✓» no existen en la
fuente predeterminada de Kivy (Roboto), por lo que se dibujan con DejaVu Sans, que Kivy incluye.
"""

import math
import os
import threading

from kivy import kivy_data_dir
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as hexc

import monedas

FUENTE_SIMBOLOS = os.path.join(kivy_data_dir, "fonts", "DejaVuSans.ttf")
COLOR_ACENTO = hexc("#1f4e9c")
COLOR_PISTA = hexc("#dcdcdc")
COLOR_EXITO = hexc("#2e9e5b")
DURACION_COPIADO = 1.5


def _mezclar(a, b, p):
    return [x + (y - x) * p for x, y in zip(a, b)]


def simbolo_markup(glifo):
    """Texto con markup que dibuja un glifo con la fuente de símbolos."""
    return "[font=%s]%s[/font]" % (FUENTE_SIMBOLOS, glifo)


# ----------------------------------------------------------------------------
# Animaciones globales
# ----------------------------------------------------------------------------
_instalado = False


def instalar_global():
    """Activa la animación de apertura de popups y la pulsación de botones (una sola vez)."""
    global _instalado
    if _instalado:
        return
    _instalado = True

    abrir_original = Popup.open

    def abrir(self, *args, **kwargs):
        destino = list(self.size_hint)
        abrir_original(self, *args, **kwargs)
        if None in destino:                       # tamaño fijo en píxeles: sin animación de escala
            return
        self.size_hint = [d * 0.9 for d in destino]
        Animation.cancel_all(self, "size_hint")
        Animation(size_hint=destino, duration=0.18, t="out_cubic").start(self)

    Popup.open = abrir

    def al_presionar(self):
        if getattr(self, "disabled", False):
            return
        Animation.cancel_all(self, "opacity")
        self.opacity = 1
        (Animation(opacity=0.7, duration=0.05) + Animation(opacity=1, duration=0.14,
                                                           t="out_quad")).start(self)

    ButtonBehavior.on_press = al_presionar


# ----------------------------------------------------------------------------
# Mensajes y alertas
# ----------------------------------------------------------------------------
def transicion_mensaje(etiqueta, texto, fondo, color, duracion=0.25):
    """Cambia el texto de una ColorLabel y hace pasar fondo y color al nuevo valor."""
    etiqueta.text = texto
    Animation.cancel_all(etiqueta, "bg_color", "color")
    Animation(bg_color=list(fondo), color=list(color), duration=duracion,
              t="out_quad").start(etiqueta)


def aparecer(widget, duracion=0.25):
    """Muestra un widget recién agregado con un fundido de entrada."""
    widget.opacity = 0
    Animation(opacity=1, duration=duracion, t="out_quad").start(widget)


def pulsar(etiqueta, c1, c2, veces=4, medio_ciclo=0.25):
    """Alterna suavemente el fondo entre c1 y c2 y termina en c1. Devuelve la animación."""
    Animation.cancel_all(etiqueta, "bg_color")
    etiqueta.bg_color = list(c1)
    secuencia = None
    for _ in range(max(1, veces)):
        tramo = (Animation(bg_color=list(c2), duration=medio_ciclo, t="in_out_sine")
                 + Animation(bg_color=list(c1), duration=medio_ciclo, t="in_out_sine"))
        secuencia = tramo if secuencia is None else secuencia + tramo
    secuencia.start(etiqueta)
    return secuencia


def cancelar_pulso(etiqueta):
    Animation.cancel_all(etiqueta, "bg_color")


# ----------------------------------------------------------------------------
# Botón «Copiar»
# ----------------------------------------------------------------------------
def crear_boton_copiar(obtener_texto, ancho=dp(92), alto=None):
    """Botón que copia el texto devuelto por «obtener_texto» al portapapeles del sistema.

    Durante 1,5 s muestra «Copiado ✓» y luego recupera su texto, sin bloquear la interfaz.
    """
    boton = Button(text="Copiar", size_hint_x=None, width=ancho, font_size="14sp", markup=True)
    if alto is not None:
        boton.size_hint_y = None
        boton.height = alto
    estado = {"evento": None}

    def restaurar(_dt=None):
        boton.text = "Copiar"
        boton.background_color = (1, 1, 1, 1)
        estado["evento"] = None

    def copiar(*_):
        texto = (obtener_texto() or "").strip()
        if estado["evento"] is not None:
            estado["evento"].cancel()
        if texto:
            Clipboard.copy(texto)
            boton.text = "Copiado " + simbolo_markup("\u2713")
            boton.background_color = COLOR_EXITO
        else:
            boton.text = "Sin código"
        estado["evento"] = Clock.schedule_once(restaurar, DURACION_COPIADO)

    boton.bind(on_release=copiar)
    return boton


# ----------------------------------------------------------------------------
# Interruptor C$ ⇄ US$
# ----------------------------------------------------------------------------
class InterruptorMoneda(ButtonBehavior, FloatLayout):
    """Interruptor de dos posiciones con la forma «C$ ⇄ US$».

    «valor» es monedas.BASE o monedas.ALTERNA. «comando(valor)» se invoca sólo cuando el usuario
    lo acciona; quien lo recibe puede rechazar el cambio llamando a fijar(valor_anterior).
    """

    valor = StringProperty(monedas.BASE)
    posicion = NumericProperty(0.0)                 # 0 = base, 1 = alterna (animada)
    activo = BooleanProperty(True)

    def __init__(self, simbolo_base=monedas.SIMBOLO_BASE, comando=None, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(160), dp(40)))
        super().__init__(**kw)
        self.comando = comando
        self._etiquetas = []
        self._izq = Label(text=simbolo_base, bold=True, font_size="14sp")
        self._cen = Label(text="\u21c4", font_name=FUENTE_SIMBOLOS, font_size="16sp",
                          color=(0.45, 0.45, 0.45, 1))
        self._der = Label(text=monedas.SIMBOLO_ALTERNA, bold=True, font_size="14sp")
        for w in (self._izq, self._cen, self._der):
            w.size_hint = (None, None)          # FloatLayout no debe redimensionarlos
            self.add_widget(w)
        with self.canvas.before:
            self._c_pista = Color(*COLOR_PISTA)
            self._r_pista = RoundedRectangle(radius=[dp(20)])
            self._c_perilla = Color(*COLOR_ACENTO)
            self._r_perilla = RoundedRectangle(radius=[dp(18)])
        self.bind(pos=self._dibujar, size=self._dibujar, posicion=self._dibujar,
                  activo=self._dibujar)
        self._dibujar()

    # geometría: [margen][zona izquierda][centro][zona derecha][margen]
    def _medidas(self):
        margen, centro = dp(3), dp(28)
        zona = (self.width - 2 * margen - centro) / 2.0
        return margen, centro, zona

    def configurar_simbolo(self, simbolo):
        self._izq.text = simbolo

    def _dibujar(self, *_):
        margen, centro, zona = self._medidas()
        self._r_pista.pos, self._r_pista.size = self.pos, self.size
        x = self.x + margen + self.posicion * (zona + centro)
        self._r_perilla.pos = (x, self.y + margen)
        self._r_perilla.size = (zona, self.height - 2 * margen)
        self._c_perilla.rgba = COLOR_ACENTO if self.activo else (0.7, 0.7, 0.7, 1)
        self._izq.pos = (self.x + margen, self.y)
        self._izq.size = (zona, self.height)
        self._cen.pos = (self.x + margen + zona, self.y)
        self._cen.size = (centro, self.height)
        self._der.pos = (self.x + margen + zona + centro, self.y)
        self._der.size = (zona, self.height)
        gris, blanco = (0.35, 0.35, 0.35, 1), (1, 1, 1, 1)
        self._izq.color = _mezclar(blanco, gris, self.posicion)
        self._der.color = _mezclar(gris, blanco, self.posicion)

    def _mover(self, destino, animar):
        meta = 1.0 if destino == monedas.ALTERNA else 0.0
        Animation.cancel_all(self, "posicion")
        if animar:
            Animation(posicion=meta, duration=0.17, t="out_cubic").start(self)
        else:
            self.posicion = meta

    def fijar(self, valor, animar=True):
        """Cambia la posición sin invocar «comando»."""
        self.valor = valor
        self._mover(valor, animar)

    def on_release(self):
        if not self.activo or self.disabled:
            return
        nuevo = monedas.ALTERNA if self.valor == monedas.BASE else monedas.BASE
        self.fijar(nuevo)
        if self.comando:
            self.comando(nuevo)


# ----------------------------------------------------------------------------
# Rueda de carga y tareas en segundo plano
# ----------------------------------------------------------------------------
class RuedaCarga(Widget):
    """Arco giratorio de longitud variable, similar al indicador de carga de Material Design."""

    color = ListProperty(COLOR_ACENTO)
    fase = NumericProperty(0.0)                     # 0..1, una vuelta del patrón
    activa = BooleanProperty(False)

    def __init__(self, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(44), dp(44)))
        super().__init__(**kw)
        self._evento = None
        with self.canvas:
            self._c_pista = Color(0.85, 0.85, 0.85, 1)
            self._l_pista = Line(width=dp(3.2), circle=(0, 0, 1))
            self._c_arco = Color(*self.color)
            self._l_arco = Line(width=dp(3.2), cap="round", circle=(0, 0, 1, 0, 90))
        self.bind(pos=self._dibujar, size=self._dibujar, fase=self._dibujar, color=self._dibujar)
        self._dibujar()

    def _dibujar(self, *_):
        cx, cy = self.center
        r = max(1, min(self.width, self.height) / 2.0 - dp(4))
        self._c_arco.rgba = self.color
        self._l_pista.circle = (cx, cy, r)
        t = self.fase
        giro = t * 360 * 2                                   # rotación continua
        longitud = 40 + 230 * (0.5 - 0.5 * math.cos(2 * math.pi * t))   # el arco crece y decrece
        inicio = giro
        self._l_arco.circle = (cx, cy, r, inicio, inicio + longitud)

    def iniciar(self):
        if self.activa:
            return
        self.activa = True
        Animation.cancel_all(self, "fase")
        self.fase = 0.0
        anim = Animation(fase=1.0, duration=1.4, t="linear")
        anim.bind(on_complete=lambda *_: self._repetir())
        anim.start(self)

    def _repetir(self):
        if self.activa:
            self.fase = 0.0
            anim = Animation(fase=1.0, duration=1.4, t="linear")
            anim.bind(on_complete=lambda *_: self._repetir())
            anim.start(self)

    def detener(self):
        self.activa = False
        Animation.cancel_all(self, "fase")


class _CapaCarga(ModalView):
    def __init__(self, texto, **kw):
        super().__init__(size_hint=(None, None), size=(dp(210), dp(130)), auto_dismiss=False,
                         background_color=(0, 0, 0, 0.0), background="", **kw)
        caja = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))
        self.rueda = RuedaCarga(pos_hint={"center_x": 0.5})
        self.texto = Label(text=texto, color=(0.15, 0.15, 0.15, 1), font_size="14sp",
                           halign="center", valign="middle")
        self.texto.bind(size=lambda w, s: setattr(w, "text_size", s))
        caja.add_widget(self.rueda)
        caja.add_widget(self.texto)
        with caja.canvas.before:
            Color(1, 1, 1, 0.97)
            self._fondo = RoundedRectangle(radius=[dp(12)])
        caja.bind(pos=lambda w, v: setattr(self._fondo, "pos", v),
                  size=lambda w, v: setattr(self._fondo, "size", v))
        self.add_widget(caja)

    def mostrar(self):
        self.open()
        self.rueda.iniciar()

    def cerrar(self):
        self.rueda.detener()
        self.dismiss()


def ejecutar(trabajo, listo=None, error=None, texto="Cargando…", retardo=0.25):
    """Ejecuta «trabajo()» en un hilo y entrega el resultado en el hilo principal.

    La rueda de carga sólo aparece si la tarea tarda más de «retardo» segundos, para evitar
    destellos en operaciones rápidas. «listo(resultado)» y «error(excepcion)» se ejecutan en el
    hilo de la interfaz. Sin «error», la excepción se vuelve a lanzar en ese hilo.

    El trabajo no debe tocar widgets ni usar conexiones SQLite creadas en el hilo principal.
    """
    estado = {"capa": None, "terminado": False}

    def mostrar(_dt):
        if not estado["terminado"]:
            estado["capa"] = _CapaCarga(texto)
            estado["capa"].mostrar()

    def entregar(resultado, excepcion):
        estado["terminado"] = True
        if estado["capa"] is not None:
            estado["capa"].cerrar()
            estado["capa"] = None
        if excepcion is not None:
            if error:
                error(excepcion)
                return
            raise excepcion
        if listo:
            listo(resultado)

    def hilo():
        try:
            resultado, excepcion = trabajo(), None
        except Exception as e:                       # se entrega al hilo principal
            resultado, excepcion = None, e
        Clock.schedule_once(lambda _dt: entregar(resultado, excepcion), 0)

    evento = Clock.schedule_once(mostrar, retardo)
    threading.Thread(target=hilo, daemon=True).start()
    return evento
