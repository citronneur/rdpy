
# https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-rdpbcgr/b6a3f5c2-0804-4c10-9d25-a321720fd23e

def CVAL(p):
    return p[0], p[1:]


def process_plane(input_data, width, height, output, j):
    ln = len(input_data)

    lastline = 0
    indexh = 0
    i = 0
    while indexh < height:
        thisline = j + (width * height * 4) - ((indexh + 1) * width * 4)
        color = 0
        indexw = 0
        i = thisline

        if lastline == 0:
            while indexw < width:
                code, input_data = CVAL(input_data)
                replen = code & 0x0F
                collen = (code >> 4) & 0xF
                revcode = (replen << 4) | collen
                if revcode <= 47 and revcode >= 16:
                    replen = revcode
                    collen = 0
                while collen > 0:
                    color, input_data = CVAL(input_data)
                    output[i] = color & 0xFF
                    i += 4
                    indexw += 1
                    collen -= 1
                while replen > 0:
                    output[i] = color & 0xFF
                    i += 4
                    indexw += 1
                    replen -= 1
        else:
            while indexw < width:
                code, input_data = CVAL(input_data)
                replen = code & 0x0F
                collen = (code >> 4) & 0x0F
                revcode = (replen << 4) | collen
                if revcode <= 47 and revcode >=16:
                    replen = revcode
                    collen = 0
                while collen >0:
                    x, input_data = CVAL(input_data)
                    if x & 1 != 0:
                        x = x >> 1
                        x = x + 1
                        color = -x
                    else:
                        x = x >> 1
                        color = x
                    x = output[indexw * 4 + lastline] + color
                    output[i] = x & 0xFF
                    i += 4
                    indexw += 1
                    collen -= 1
                while replen > 0:
                    x = output[indexw * 4 + lastline] + color
                    output[i] = x & 0xFF
                    i += 4
                    indexw += 1
                    replen -= 1
        indexh += 1
        lastline = thisline

    return ln - len(input_data), input_data


def bitmap_decompress4(input_data, width, height):
    BPP = 4
    size = width * height * BPP
    output = bytearray(size)

    code, input_data = CVAL(input_data)
    # code should be 0x10 for RDP 32bpp compressed bitmap

    total = 1

    process_ln, input_data = process_plane(input_data, width, height, output, 3)
    total += process_ln

    process_ln, input_data = process_plane(input_data, width, height, output, 2)
    total += process_ln

    process_ln, input_data = process_plane(input_data, width, height, output, 1)
    total += process_ln

    process_ln, input_data = process_plane(input_data, width, height, output, 0)
    total += process_ln

    # Force alpha channel (byte[3] of each pixel) to 0xFF for Qt Format_RGB32 compatibility.
    # RDP 32bpp compressed bitmaps use the alpha plane for internal encoding,
    # but Qt Format_RGB32 requires byte[3] = 0xFF for opaque pixels.
    output[3::4] = b'\xff' * (width * height)

    return bytes(output)
