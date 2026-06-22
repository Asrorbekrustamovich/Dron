package com.dron.project.ui

import android.content.Context
import android.graphics.Canvas
import android.util.AttributeSet
import android.view.View

/**
 * Overlay View — hozir bo'sh. AI aniqlash serverda ishlaydi.
 * Bu view faqat FPV ustida turadi, kerak bo'lsa kelajakda
 * serverdan kelgan natijalarni chizish uchun ishlatiladi.
 */
class OverlayView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = 0
) : View(context, attrs, defStyleAttr) {

    fun clear() {
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        // AI aniqlash serverda ishlaydi — bu view hozir bo'sh
    }
}
