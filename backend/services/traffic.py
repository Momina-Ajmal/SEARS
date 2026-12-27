from datetime import datetime


def traffic_factor(when=None):
    """
    SIMULATED congestion multiplier for travel time in Lahore.
    This is not live traffic data: it follows typical rush hours, and the report
    should say so. 1.0 means free flowing roads, 1.6 means heavy congestion.
    """
    when = when or datetime.now()
    hour = when.hour + when.minute / 60

    if when.weekday() == 6:                  # Sunday: lighter traffic
        return 1.0 if 8 <= hour < 22 else 0.9
    if 8 <= hour < 10.5:                     # morning rush
        return 1.5
    if 17 <= hour < 20.5:                    # evening rush
        return 1.6
    if 12 <= hour < 14:                      # lunch time
        return 1.2
    if hour >= 22 or hour < 6:               # night
        return 0.9
    return 1.1