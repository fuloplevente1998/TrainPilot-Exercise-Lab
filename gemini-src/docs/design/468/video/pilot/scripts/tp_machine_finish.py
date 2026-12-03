"""Támaszok és gépkarok finomítása a 3. csomag után."""

import bpy


def extend_preacher_support(pad):
    """A párna lejtő alján hosszabb felület tartja meg a könyököt."""
    for vertex in pad.data.vertices:
        if vertex.co.y < 0:
            vertex.co.y -= 0.045
    pad.data.update()
    bpy.context.view_layer.update()


def build_abduction_bracket(props, pad, side):
    """Az ülés alól érkező gépkar láthatóan a külső combpárnához csatlakozik."""
    tip = (side * 0.045, 0.0, -0.13)
    props.box(
        f"EQ_HipArmMount.{pad.name.rsplit('.', 1)[-1]}",
        (0.045, 0.095, 0.13),
        loc=(tip[0] * 0.72, tip[1], -0.085),
        parent=pad,
        mat_key="steel",
    )
    return tip
