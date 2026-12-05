from apscheduler.schedulers.background import BackgroundScheduler

# Global scheduler instance for running background tasks
scheduler = BackgroundScheduler()
scheduler.start()
