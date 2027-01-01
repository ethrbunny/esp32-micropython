
import framebuf


class SSD1306_I2C:

    def __init__(self, width, height, i2c, addr=0x3C, col_offset=0):
        self.width = width
        self.height = height
        self.i2c = i2c
        self.addr = addr
        self.col_offset = col_offset

        self.buffer = bytearray(width * height // 8)

        self.framebuf = framebuf.FrameBuffer(
            self.buffer, width, height, framebuf.MONO_VLSB
        )

        self.init_display()

    def write_cmd(self, *cmds):
        self.i2c.writeto(
            self.addr,
            b'\x00' + bytes(cmds)
        )

    def init_display(self):

        self.write_cmd(
            0xAE,                   # Display off
            0xD5, 0x80,             # Clock divide
            0xA8, self.height - 1,  # Multiplex ratio
            0xD3, 0x00,             # Display offset
            0x40,                   # Start line
            0x8D, 0x14,             # Charge pump
            0x20, 0x00,             # Horizontal addressing
            0xA1,                   # Segment remap
            0xC8,                   # COM scan direction
            0xDA, 0x12,             # COM pin configuration
            0x81, 0x7F,             # Contrast
            0xD9, 0xF1,             # Pre-charge
            0xDB, 0x40,             # VCOMH
            0xA4,                   # Display follows RAM
            0xA6,                   # Normal display
            0xAF                    # Display on
        )

        self.fill(0)
        self.show()

    def show(self):

        self.write_cmd(
            0x21,
            self.col_offset,
            self.col_offset + self.width - 1,
            0x22,
            0,
            self.height // 8 - 1
        )

        data = bytearray(1 + len(self.buffer))
        data[0] = 0x40
        data[1:] = self.buffer

        self.i2c.writeto(self.addr, data)

    def fill(self, color):
        self.framebuf.fill(color)

    def pixel(self, x, y, color):
        self.framebuf.pixel(x, y, color)

    def text(self, string, x, y, color=1):
        self.framebuf.text(string, x, y, color)
