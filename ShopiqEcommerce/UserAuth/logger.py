import logging
import os
from logging.handlers import TimedRotatingFileHandler
from datetime import datetime, timedelta
import glob

# Set up the logger
base_directory = os.path.dirname(os.path.abspath(__file__))
log_directory = os.path.join(base_directory, 'users_log_files')
if not os.path.exists(log_directory):
    os.makedirs(log_directory)

log_file_path = os.path.join(log_directory, 'app.log')

user_logger = logging.getLogger('UserLogger')
user_logger.setLevel(logging.DEBUG)

handler = TimedRotatingFileHandler(log_file_path, when="midnight", interval=1, backupCount=10)
handler.suffix = "%Y-%m-%d"
handler.setLevel(logging.DEBUG)

formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)

user_logger.addHandler(handler)

# Function to clean up old log files and keep only the last 10 days
def cleanup_old_logs():
    log_files = glob.glob(os.path.join(log_directory, 'app.log.*'))
    ten_days_ago = datetime.now() - timedelta(days=10)
    for log_file in log_files:
        try:
            date_str = os.path.basename(log_file).rsplit('.', 1)[-1]
            log_date = datetime.strptime(date_str, "%Y-%m-%d")
            if log_date < ten_days_ago:
                os.remove(log_file)
                user_logger.info(f"Deleted old log file: {log_file}")
        except Exception as e:
            import traceback
            user_logger.error(f"Error processing log file {log_file}: {e}\n{traceback.format_exc()}")
            
# Clean up old log files
cleanup_old_logs()