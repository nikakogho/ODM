"""Guard-conditioned reference demand, not a sensor-qualified controller."""
from scripts import n10_service_control as loss


def smooth(u):
    u=max(0.,min(1.,u));return 10*u**3-15*u**4+6*u**5


def target(t,length,travel):
    u=max(0.,min(1.,t-.4))
    return length+travel*smooth(u),travel*(30*u*u-60*u**3+30*u**4),travel*(60*u-180*u*u+120*u**3)


def force(s,*,length,travel,mass,motion_authorized,unload_authorized,preload_failed=False):
    feed=-mass*9.81
    if preload_failed:return 0.
    if s.time<.2:return feed*smooth(s.time/.15)
    if unload_authorized and s.time>=2.:
        return 0. if s.time>=2.3 else feed*(1-smooth((s.time-2.)/.3))
    position,velocity,acceleration=target(s.time,length,travel if motion_authorized else 0.)
    requested=feed+mass*acceleration-4000*(s.q[6]-position)-1000*(s.v[6]-velocity)
    return loss.compensate(requested,float(s.v[-1]))
