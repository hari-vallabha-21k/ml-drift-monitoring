class Notifier:
    def __init__(self):
        self.channels = []
    
    def send_alert(self, message, severity="info"):
        pass
    
    def add_channel(self, channel):
        self.channels.append(channel)
