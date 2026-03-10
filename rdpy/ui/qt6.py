#
# Copyright (c) 2014-2015 Sylvain Peyrefitte
#
# This file is part of rdpy.
#
# rdpy is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#

"""
Qt specific code

QRemoteDesktop is a widget use for render in rdpy
"""

from PyQt6 import QtCore, QtGui, QtWidgets
from rdpy.protocol.rdp.rdp import RDPClientObserver
from rdpy.core.error import CallPureVirtualFuntion
import sys

from rdpy.core import rle
import rdpy.core.log as log

class QAdaptor(object):
    """
    @summary:  Adaptor model with link between protocol
                And Qt widget 
    """
    def sendMouseEvent(self, e, isPressed):
        """
        @summary: Interface to send mouse event to protocol stack
        @param e: QMouseEvent
        @param isPressed: event come from press or release action
        """
        raise CallPureVirtualFuntion("%s:%s defined by interface %s"%(self.__class__, "sendMouseEvent", "QAdaptor")) 
        
    def sendKeyEvent(self, e, isPressed):
        """
        @summary: Interface to send key event to protocol stack
        @param e: QEvent
        @param isPressed: event come from press or release action
        """
        raise CallPureVirtualFuntion("%s:%s defined by interface %s"%(self.__class__, "sendKeyEvent", "QAdaptor"))
     
    def sendWheelEvent(self, e):
        """
        @summary: Interface to send wheel event to protocol stack
        @param e: QWheelEvent
        """
        raise CallPureVirtualFuntion("%s:%s defined by interface %s"%(self.__class__, "sendWheelEvent", "QAdaptor")) 
    
    def closeEvent(self, e):
        """
        @summary: Call when you want to close connection
        @param: QCloseEvent
        """ 
        raise CallPureVirtualFuntion("%s:%s defined by interface %s"%(self.__class__, "closeEvent", "QAdaptor"))
    
def qtImageFormatFromRFBPixelFormat(pixelFormat):
    """
    @summary: convert RFB pixel format to QtGui.QImage format
    """
    if pixelFormat.BitsPerPixel.value == 32:
        return QtGui.QImage.Format.Format_RGB32
    elif pixelFormat.BitsPerPixel.value == 16:
        return QtGui.QImage.Format.Format_RGB16

def RDPBitmapToQtImage(width, height, bitsPerPixel, isCompress, data):
    image = None

    # Ensure data is bytes for QImage compatibility
    if isinstance(data, str):
        data = data.encode('latin-1')
    elif not isinstance(data, (bytes, bytearray)):
        data = bytes(data)

    if bitsPerPixel == 15:
        if isCompress:
            buf = rle.bitmap_decompress(data, width, height, 2)
            image = QtGui.QImage(buf, width, height, width * 2, QtGui.QImage.Format.Format_RGB555)
            image = image.mirrored(False, True)  # Flip vertically; also ensures the buffer is not garbage-collected
        else:
            image = QtGui.QImage(data, width, height, width * 2, QtGui.QImage.Format.Format_RGB555)
            image = image.mirrored(False, True)
    
    elif bitsPerPixel == 16:
        if isCompress:
            buf = rle.bitmap_decompress(data, width, height, 2)
            image = QtGui.QImage(buf, width, height, width * 2, QtGui.QImage.Format.Format_RGB16)
            image = image.mirrored(False, True)
        else:
            image = QtGui.QImage(data, width, height, width * 2, QtGui.QImage.Format.Format_RGB16)
            image = image.mirrored(False, True)
    
    elif bitsPerPixel == 24:
        if isCompress:
            buf = rle.bitmap_decompress(data, width, height, 3)
            image = QtGui.QImage(buf, width, height, width * 3, QtGui.QImage.Format.Format_RGB888)
            # RDP sends BGR order; swap R and B to match Qt's RGB888 expectation
            image = image.rgbSwapped()
            image = image.mirrored(False, True)
        else:
            image = QtGui.QImage(data, width, height, width * 3, QtGui.QImage.Format.Format_RGB888)
            # RDP sends BGR order; swap R and B to match Qt's RGB888 expectation
            image = image.rgbSwapped()
            image = image.mirrored(False, True)
    
    elif bitsPerPixel == 32:
        if isCompress:
            # bitmap_decompress4 already forces alpha to 0xFF and decodes planes
            # in [B, G, R, 0xFF] order matching Qt Format_RGB32 on little-endian
            buf = rle.bitmap_decompress4(data, width, height)
            image = QtGui.QImage(buf, width, height, width * 4, QtGui.QImage.Format.Format_RGB32)
            image = image.mirrored(False, True)
        else:
            # RDP sends [B, G, R, A] per pixel; Qt Format_RGB32 on little-endian
            # expects [B, G, R, 0xFF]. Force the alpha byte to 0xFF.
            raw = bytearray(data)
            raw[3::4] = b'\xff' * (width * height)
            image = QtGui.QImage(bytes(raw), width, height, width * 4, QtGui.QImage.Format.Format_RGB32)
            image = image.mirrored(False, True)
    else:
        log.error("Receive image in bad format")
        image = QtGui.QImage(width, height, QtGui.QImage.Format.Format_RGB32)
    return image

  
class RDPClientQt(RDPClientObserver, QAdaptor):
    """
    @summary: Adaptor for RDP client
    """
    def __init__(self, controller, width, height):
        """
        @param controller: {RDPClientController} RDP controller
        @param width: {int} width of widget
        @param height: {int} height of widget
        """
        RDPClientObserver.__init__(self, controller)
        self._widget = QRemoteDesktop(width, height, self)
        #set widget screen to RDP stack
        controller.setScreen(width, height)
        
    def getWidget(self):
        """
        @return: widget use for render
        """
        return self._widget
    
    def sendMouseEvent(self, e, isPressed):
        """
        @summary: Convert Qt mouse event to RDP mouse event
        @param e: qMouseEvent
        @param isPressed: event come from press(true) or release(false) action
        """
        button = e.button()
        buttonNumber = 0
        if button == QtCore.Qt.MouseButton.LeftButton:
            buttonNumber = 1
        elif button == QtCore.Qt.MouseButton.RightButton:
            buttonNumber = 2
        elif button == QtCore.Qt.MouseButton.MiddleButton:
            buttonNumber = 3  
        self._controller.sendPointerEvent(int(e.pos().x()), int(e.pos().y()), buttonNumber, isPressed)
        
    def sendKeyEvent(self, e, isPressed):
        """
        @summary: Convert Qt key press event to RDP press event
        @param e: QKeyEvent
        @param isPressed: event come from press or release action
        """
        code = e.nativeScanCode()
        if sys.platform == "linux2":
            code -= 8
        self._controller.sendKeyEventScancode(code, isPressed)
        
    def sendWheelEvent(self, e):
        """
        @summary: Convert Qt wheel event to RDP Wheel event
        @param e: QKeyEvent
        @param isPressed: event come from press or release action
        """
        delta = e.pixelDelta().y()
        self._controller.sendWheelEvent(int(e.position().x()), int(e.position().y()), abs(delta) // (8 * 15), delta < 0, True)
    
    def closeEvent(self, e):
        """
        @summary: Convert Qt close widget event into close stack event
        @param e: QCloseEvent
        """
        self._controller.close()
    
    def onUpdate(self, destLeft, destTop, destRight, destBottom, width, height, bitsPerPixel, isCompress, data):
        """
        @summary: Notify bitmap update
        @param destLeft: {int} xmin position
        @param destTop: {int} ymin position
        @param destRight: {int} xmax position because RDP can send bitmap with padding
        @param destBottom: {int} ymax position because RDP can send bitmap with padding
        @param width: {int} width of bitmap
        @param height: {int} height of bitmap
        @param bitsPerPixel: {int} number of bit per pixel
        @param isCompress: {bool} use RLE compression
        @param data: {str} bitmap data
        """
        log.debug(f"RDPClientQt.onUpdate() dest=({destLeft},{destTop},{destRight},{destBottom}) size={width}x{height} bpp={bitsPerPixel} compress={isCompress} datalen={len(data) if data else 0}")
        image = RDPBitmapToQtImage(width, height, bitsPerPixel, isCompress, data)
        log.debug(f"RDPClientQt.onUpdate() image isNull={image.isNull() if image is not None else 'None'}")
        #if image need to be cut
        #For bit alignement server may send more than image pixel
        self._widget.notifyImage(destLeft, destTop, image, destRight - destLeft + 1, destBottom - destTop + 1)
    
    def onReady(self):
        """
        @summary: Call when stack is ready
        @see: rdp.RDPClientObserver.onReady
        """
        #do something maybe a loader
        
    def onSessionReady(self):
        """
        @summary: Windows session is ready
        @see: rdp.RDPClientObserver.onSessionReady
        """
        pass
    
    def onClose(self):
        """
        @summary: Call when stack is close
        @see: rdp.RDPClientObserver.onClose
        """
        #do something maybe a message

        
class QRemoteDesktop(QtWidgets.QWidget):
    """
    @summary: Qt display widget
    """
    _updateSignal = QtCore.pyqtSignal(int, int, QtGui.QImage, int, int)

    def __init__(self, width, height, adaptor):
        """
        @param adaptor: {QAdaptor}
        @param width: {int} width of widget
        @param height: {int} height of widget
        """
        super(QRemoteDesktop, self).__init__()
        #adaptor use to send
        self._adaptor = adaptor
        self._buffer = None
        #bind mouse event
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self._updateSignal.connect(self._doNotifyImage)
        #set correct size; this sets self._buffer via the overridden resize()
        self.resize(width, height)
    
    def notifyImage(self, x, y, qimage, width, height):
        """
        @summary: Function called from QAdaptor
        @param x: x position of new image
        @param y: y position of new image
        @param qimage: new QImage
        @param width: width of the image region
        @param height: height of the image region
        """
        self._updateSignal.emit(x, y, qimage, width, height)

    def _doNotifyImage(self, x, y, qimage, width, height):
        """
        @summary: Slot connected to _updateSignal, runs on the Qt main thread
        @param x: x position of new image
        @param y: y position of new image
        @param qimage: new QImage
        @param width: width of the image region
        @param height: height of the image region
        """
        log.debug(f"QRemoteDesktop._doNotifyImage() x={x} y={y} w={width} h={height} imageNull={qimage.isNull()}")
        #fill buffer image
        with QtGui.QPainter(self._buffer) as qp:
            qp.drawImage(x, y, qimage, 0, 0, width, height)
        #force update
        self.update()
        
    def resize(self, width, height):
        """
        @summary: override resize function
        @param width: {int} width of widget
        @param height: {int} height of widget
        """
        QtWidgets.QWidget.resize(self, width, height)
        self._buffer = QtGui.QImage(width, height, QtGui.QImage.Format.Format_RGB32)
        
    def paintEvent(self, e):
        """
        @summary: Call when Qt renderer engine estimate that is needed
        @param e: QEvent
        """
        #draw in widget
        with QtGui.QPainter(self) as qp:
            qp.drawImage(0, 0, self._buffer)
        
    def mouseMoveEvent(self, event):
        """
        @summary: Call when mouse move
        @param event: QMouseEvent
        """
        self._adaptor.sendMouseEvent(event, False)
        
    def mousePressEvent(self, event):
        """
        @summary: Call when button mouse is pressed
        @param event: QMouseEvent
        """
        self._adaptor.sendMouseEvent(event, True)
        
    def mouseReleaseEvent(self, event):
        """
        @summary: Call when button mouse is released
        @param event: QMouseEvent
        """
        self._adaptor.sendMouseEvent(event, False)
        
    def keyPressEvent(self, event):
        """
        @summary: Call when button key is pressed
        @param event: QKeyEvent
        """
        self._adaptor.sendKeyEvent(event, True)
        
    def keyReleaseEvent(self, event):
        """
        @summary: Call when button key is released
        @param event: QKeyEvent
        """
        self._adaptor.sendKeyEvent(event, False)
        
    def wheelEvent(self, event):
        """
        @summary: Call on wheel event
        @param event:    QWheelEvent
        """
        self._adaptor.sendWheelEvent(event)
        
    def closeEvent(self, event):
        """
        @summary: Call when widget is closed
        @param event: QCloseEvent
        """
        self._adaptor.closeEvent(event)
