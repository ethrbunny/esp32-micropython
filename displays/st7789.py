
import framebuf
from time import sleep

import time


class ST7789:

    def __init__(self, spi, width, height, cs, dc, reset):
        self.spi = spi
        self.width = width
        self.height = height
        self.cs = cs
        self.dc = dc
        self.reset = reset

        self.cs.value(1)
        self.dc.value(0)

        self.reset.value(1)
        time.sleep_ms(50)
        self.reset.value(0)
        time.sleep_ms(50)
        self.reset.value(1)
        time.sleep_ms(150)

        self._command(0x01)
        time.sleep_ms(150)
        self._command(0x11)
        time.sleep_ms(120)
        self._command(0x3A, b'\x55')
        self._command(0x36, b'\x00')
        self._command(0x21)
        self._command(0x13)
        self._command(0x29)
        time.sleep_ms(100)

        self.fill(0x0000)

    def _command(self, command, data=None):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytes([command]))

        if data:
            self.dc.value(1)
            self.spi.write(data)

        self.cs.value(1)

    def _set_window(self, x0, y0, x1, y1):
        self._command(
            0x2A,
            bytes([
                (x0 >> 8) & 0xFF, x0 & 0xFF,
                (x1 >> 8) & 0xFF, x1 & 0xFF
            ])
        )

        self._command(
            0x2B,
            bytes([
                (y0 >> 8) & 0xFF, y0 & 0xFF,
                (y1 >> 8) & 0xFF, y1 & 0xFF
            ])
        )

    def _write_pixels(self, data):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(b'\x2C')
        self.dc.value(1)
        self.spi.write(data)
        self.cs.value(1)

    def fill(self, color):
        hi = (color >> 8) & 0xFF
        lo = color & 0xFF

        self._set_window(
            0, 0,
            self.width - 1,
            self.height - 1
        )

        block = bytes([hi, lo]) * 256

        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(b'\x2C')
        self.dc.value(1)

        for _ in range((self.width * self.height) // 256):
            self.spi.write(block)

        self.cs.value(1)

    def fill_rect(self, x, y, width, height, color):
        if width <= 0 or height <= 0:
            return

        # Clip to display boundaries
        if x < 0:
            width += x
            x = 0

        if y < 0:
            height += y
            y = 0

        if x + width > self.width:
            width = self.width - x

        if y + height > self.height:
            height = self.height - y

        if width <= 0 or height <= 0:
            return

        # Set drawing area
        self._set_window(
            x, y,
            x + width - 1,
            y + height - 1
        )

        # Build RGB565 pixel data
        hi = (color >> 8) & 0xFF
        lo = color & 0xFF

        row = bytes([hi, lo]) * width
        data = row * height

        # Send pixels using the driver's RAMWR command
        self._write_pixels(data)

    def pixel(self, x, y, color):
        if not (0 <= x < self.width and 0 <= y < self.height):
            return

        self._set_window(x, y, x, y)

        hi = (color >> 8) & 0xFF
        lo = color & 0xFF
        self._write_pixels(bytes([hi, lo]))

    def text(self, message, x, y, color=0xFFFF, background=None):
        message = str(message)

        if not message:
            return

        width = len(message) * 8
        height = 8

        buffer = bytearray(width * height // 8)

        fb = framebuf.FrameBuffer(
            buffer,
            width,
            height,
            framebuf.MONO_HLSB
        )

        fb.fill(0)
        fb.text(message, 0, 0, 1)

        # Clip text to display boundaries.
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + width)
        y1 = min(self.height, y + height)

        if x0 >= x1 or y0 >= y1:
            return

        # RGB565 pixel buffer, high byte first.
        output = bytearray((x1 - x0) * (y1 - y0) * 2)
        index = 0

        for row in range(y0, y1):
            for col in range(x0, x1):
                if fb.pixel(col - x, row - y):
                    pixel_color = color
                elif background is not None:
                    pixel_color = background
                else:
                    pixel_color = None

                if pixel_color is not None:
                    output[index] = (pixel_color >> 8) & 0xFF
                    output[index + 1] = pixel_color & 0xFF
                else:
                    # Transparent background: preserve existing pixels.
                    # This path is handled below by using pixel writes.
                    output[index] = 0
                    output[index + 1] = 0

                index += 2

        if background is None:
            # Transparent text: draw foreground pixels only.
            for row in range(y0, y1):
                for col in range(x0, x1):
                    if fb.pixel(col - x, row - y):
                        self.pixel(col, row, color)
        else:
            self._set_window(x0, y0, x1 - 1, y1 - 1)
            self._write_pixels(output)

