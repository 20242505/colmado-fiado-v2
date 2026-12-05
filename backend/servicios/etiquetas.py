from io import BytesIO
from xml.etree import ElementTree

from barcode import get_barcode_class
from barcode.writer import ImageWriter, SVGWriter
from PIL import Image, ImageDraw, ImageFont

OPCIONES = {"module_width": 0.34, "module_height": 12, "quiet_zone": 4.5, "font_size": 9}
ALGORITMOS = {"code128": "code128", "ean13": "ean13", "ean8": "ean8", "upca": "upc"}
NS = "{http://www.w3.org/2000/svg}"


def etiqueta(codigo, formato_codigo, titulo, precio, formato, copias):
    constructor = get_barcode_class(ALGORITMOS[formato_codigo])
    salida = BytesIO()
    pie = f"RD$ {precio:.2f}" if precio is not None else ""
    if formato == "svg":
        constructor(codigo, writer=SVGWriter()).write(salida, OPCIONES)
        svg = ElementTree.fromstring(salida.getvalue())
        width = float(svg.get("width").removesuffix("mm"))
        height = float(svg.get("height").removesuffix("mm"))
        svg.set("height", f"{height + 9}mm")
        contenedor = ElementTree.SubElement(svg, NS + "g", {"transform": "translate(0,34)"})
        for componente in list(svg)[:-1]:
            svg.remove(componente)
            contenedor.append(componente)
        estilo = {"x": f"{width / 2}mm", "y": "4mm", "font-size": "10", "text-anchor": "middle", "font-family": "sans-serif"}
        ElementTree.SubElement(svg, NS + "text", estilo).text = titulo[:32]
        ElementTree.SubElement(svg, NS + "text", estilo | {"y": f"{height + 8}mm"}).text = pie
        return ElementTree.tostring(svg, encoding="utf-8", xml_declaration=True), "image/svg+xml"

    constructor(codigo, writer=ImageWriter()).write(salida, OPCIONES | {"dpi": 300})
    raster = Image.open(salida).convert("RGB")
    ancho = max(430, raster.width)
    resultado = Image.new("RGB", (ancho, raster.height + 96), "white")
    resultado.paste(raster, ((ancho - raster.width) // 2, 52))
    dibujar = ImageDraw.Draw(resultado)
    fuente = ImageFont.load_default(size=23)
    dibujar.text((ancho / 2, 22), titulo[:35], font=fuente, fill="black", anchor="mm")
    dibujar.text((ancho / 2, resultado.height - 21), pie, font=fuente, fill="black", anchor="mm")
    salida = BytesIO()
    if formato == "pdf":
        resultado.save(salida, "PDF", resolution=300, save_all=True, append_images=[resultado] * (copias - 1))
        return salida.getvalue(), "application/pdf"
    resultado.save(salida, "PNG", dpi=(300, 300))
    return salida.getvalue(), "image/png"
