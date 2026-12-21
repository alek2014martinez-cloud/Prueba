# Inventario de cosméticos (Android)

Aplicación móvil para el control de inventario y la facturación de un negocio de cosméticos.
Está desarrollada en Python con Kivy y se empaqueta con Buildozer. Comparte lógica de negocio
con la versión de escritorio (Tkinter), que ofrece además una página web para celulares.

## Funciones

- Inventario con alta, edición, baja y ajuste de stock; lectura por escáner o entrada manual.
- Facturación con carrito, descuento, IVA, forma de pago, anulación e historial.
- Impresión de facturas mediante el diálogo del sistema y de etiquetas en impresoras térmicas Bluetooth.
- Reporte de ventas del mes y exportación del inventario en formato CSV.
- Botón **Copiar** junto al código de barras del formulario de producto (confirmación «Copiado ✓» durante 1,5 s).
- Interruptor **C$ ⇄ US$** en la factura, en el inventario y en el formulario de producto.
- Indicador de carga durante el reporte mensual, la exportación y la conexión con la PC.
- Conexión con la versión de escritorio mediante el botón **PC**.

## Moneda y tasa de cambio

- Los precios y costos de los productos se almacenan siempre en la moneda base.
- La tasa de cambio (unidades de moneda base por 1 US$, hasta 4 decimales) se escribe en la pestaña
  Factura y se guarda en la tabla `config` con la clave `tasa_cambio`.
- Una factura se guarda en la moneda en que se emitió: la tabla `facturas` registra `moneda` y `tasa`.
- El reporte mensual convierte las facturas en moneda alterna a moneda base con la tasa de cada una.
- La visualización del inventario en US$ no modifica los datos almacenados.

## Estructura

| Archivo | Descripción |
| --- | --- |
| `main.py` | Interfaz, base de datos y lógica principal. |
| `extras.py` | Ajustes, contraseña, cobro completo, anulación, reporte mensual y exportación. |
| `pc.py` | Conexión con la versión de escritorio. |
| `animaciones.py` | Transiciones, interruptor de moneda, indicador de carga y botón Copiar. |
| `monedas.py` | Conversión entre monedas (sin dependencias de interfaz; idéntico al de escritorio). |
| `impresion/` | Impresión de etiquetas por Bluetooth. |

## Compilación

```
buildozer -v android debug
```

Los módulos nuevos están en el directorio raíz, por lo que `source.include_exts = py,...` los incluye
sin cambios adicionales. La fuente DejaVu Sans utilizada para los símbolos `⇄` y `✓` forma parte de
Kivy. El flujo `.github/workflows/build-apk.yml` no requiere modificaciones.
