"""Real slider geometry, preview while scrubbing, one media seek on release."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import QSlider,QStyle,QStyleOptionSlider


class SeekSlider(QSlider):
    previewRequested=Signal(int)
    keyboardSeek=Signal()
    def __init__(self):
        super().__init__(Qt.Orientation.Horizontal);self.setTracking(False);self._grip=0
    def handle_rect(self):
        option=QStyleOptionSlider();self.initStyleOption(option)
        from .theme import style_of
        return style_of(self).subControlRect(QStyle.ComplexControl.CC_Slider,option,QStyle.SubControl.SC_SliderHandle,self)
    def value_at(self,x):
        option=QStyleOptionSlider();self.initStyleOption(option);handle=self.handle_rect()
        return QStyle.sliderValueFromPosition(self.minimum(),self.maximum(),round(x-self._grip-handle.width()/2),max(1,self.width()-handle.width()),option.upsideDown)
    def mousePressEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or not self.isEnabled():return super().mousePressEvent(event)
        handle=self.handle_rect();self._grip=event.position().x()-handle.center().x() if handle.contains(event.position().toPoint()) else 0
        self.setFocus(Qt.FocusReason.MouseFocusReason);self.setSliderDown(True)
        value=self.value_at(event.position().x());self.setSliderPosition(value);self.previewRequested.emit(value);event.accept()
    def mouseMoveEvent(self,event):
        if not self.isSliderDown():return super().mouseMoveEvent(event)
        value=self.value_at(event.position().x());self.setSliderPosition(value);self.previewRequested.emit(value);event.accept()
    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton or not self.isSliderDown():return super().mouseReleaseEvent(event)
        value=self.value_at(event.position().x());self.setSliderPosition(value);self.setValue(value);self.setSliderDown(False);self._grip=0;event.accept()
    def keyPressEvent(self,event):
        before=self.value();super().keyPressEvent(event)
        if self.value()!=before:self.keyboardSeek.emit()
    def wheelEvent(self,event):
        before=self.value();super().wheelEvent(event)
        if self.value()!=before:self.keyboardSeek.emit()
