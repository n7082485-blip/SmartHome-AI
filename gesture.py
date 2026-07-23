import math


def _distance(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def _angle(a, b, c):
    ba = (a.x - b.x, a.y - b.y)
    bc = (c.x - b.x, c.y - b.y)
    ba_len, bc_len = math.hypot(*ba), math.hypot(*bc)
    if not ba_len or not bc_len:
        return 0.0
    cosine = (ba[0] * bc[0] + ba[1] * bc[1]) / (ba_len * bc_len)
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def _extended(lm, mcp, pip, dip, tip):
    return (
        _angle(lm[mcp], lm[pip], lm[dip]) > 150
        and _angle(lm[pip], lm[dip], lm[tip]) > 140
        and _distance(lm[tip], lm[0]) > _distance(lm[pip], lm[0]) * 1.08
    )


def recognize_gesture(hand_landmarks):
    """Recognize three deliberately distinct commands from normalized landmarks."""
    lm = hand_landmarks.landmark
    palm = max(_distance(lm[0], lm[9]), _distance(lm[5], lm[17]), 1e-6)
    index = _extended(lm, 5, 6, 7, 8)
    middle = _extended(lm, 9, 10, 11, 12)
    ring = _extended(lm, 13, 14, 15, 16)
    pinky = _extended(lm, 17, 18, 19, 20)
    thumb_angle = _angle(lm[2], lm[3], lm[4])
    thumb = thumb_angle > 145 and _distance(lm[4], lm[0]) > _distance(lm[3], lm[0]) * 1.06

    if _distance(lm[4], lm[8]) / palm < 0.32 and sum((middle, ring, pinky)) >= 2:
        return "确认"
    if index and middle and ring and pinky and (thumb or _distance(lm[4], lm[5]) > palm * 0.55):
        return "关闭"
    thumb_up = lm[4].y < lm[3].y - palm * 0.03 and lm[4].y < lm[2].y
    if thumb and not any((index, middle, ring, pinky)) and thumb_up:
        return "开启"
    return "未知"

