import sys, os, gc, io, subprocess, datetime, threading, webbrowser, shutil

DRY_RUN = False
FILENAME_VALID_CHARS = '-_()abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
WM_GETICON = 0x7F

def shell_escape(args):
  eargs = []
  for arg in args:
    arg = arg.replace('"', '\\"')
    if ' ' in arg:
      arg = '"' + arg + '"'
    eargs.append(arg)
  return ' '.join(eargs)

def terminal_supports_hyperlinks():
  if 'KONSOLE_VERSION' in os.environ:
    return True
  if any((i in os.environ for i in ('XTERM_VERSION', 'ZUTTY_VERSION'))):
    return False
  if os.environ.get('COLORTERM') == 'rxvt-xpm':
    return False
  if sys.platform in ('win32', 'cygwin'):
    import ctypes
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if not hwnd:
      return False
    icon = ctypes.windll.user32.SendMessageW(hwnd, WM_GETICON, 0, 0)
    ctypes.windll.kernel32.CloseHandle(hwnd)
    # icon will be null if running in newer windows terminal
    return not icon
  # Most modern terminals support hyperlinks so assume True as the default
  return True

def should_open_log_in_graphical_editor():
  if sys.platform == 'linux':
    display_vars = ('DISPLAY', 'WAYLAND_DISPLAY')
    if not any((k in os.environ for k in display_vars)):
      return False
  return not terminal_supports_hyperlinks()

if not DRY_RUN:
  prbsync = shutil.which('prbsync')
  if prbsync:
    subprocess.check_call((prbsync, 'auto_sync'))
    print('')

# Generate a results file with a name based on the command and current time
now = datetime.datetime.now()
command = sys.argv[1:]
fname_command = ''.join(c if c in FILENAME_VALID_CHARS else '_' for c in '_'.join(command))
results_fname = now.strftime('%Y-%m-%d_%H-%M-%S_')+fname_command+'.txt'
results_file_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'Logs', results_fname)
if not DRY_RUN:
  results_file = open(results_file_path, 'ab')
else:
  results_file = io.BytesIO()

line_buffer = io.BytesIO()
def buffer_and_print_char(char):
  global line_buffer

  sys.stdout.buffer.write(char)
  sys.stdout.flush()

  if char == b'\b':
    line_buffer.seek(-1, io.SEEK_CUR)
  elif char == b'\r':
    line_buffer.seek(0)
  elif char == b'\n':
    line_buffer.seek(0)
    results_file.write(line_buffer.read() + b'\n')
    line_buffer = io.BytesIO()
  else:
    line_buffer.write(char)

# Output a header with the command and the time the command was run to the results file
results_file.write(b'Command: ' + shell_escape(command).encode() + b'\n')
results_file.write(now.strftime('Time: %Y-%m-%d %I:%M:%S %p\n\n').encode())

# Start running the command
proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

# Listen for output from the command
def output_worker():
  while True:
    char = proc.stdout.read(1)
    if not char:
      break
    buffer_and_print_char(char)
worker_thread = threading.Thread(target=output_worker)
worker_thread.start()

# Wait for the process to finish and record the return code
try:
  return_code = proc.wait()
except KeyboardInterrupt:
  return_code = proc.poll()
worker_thread.join()
results_file.write(b'\nReturn Code: '+str(return_code).encode()+b'\n')

# Flush and open the results file (on most platforms this should use the default text editor)
if not DRY_RUN:
  results_file.flush()
  results_file.close()
  gc.collect()
  if prbsync and not os.environ.get('ResultsLoggerSkipPostSync'):
    subprocess.check_call((prbsync, 'auto'))
  if should_open_log_in_graphical_editor():
    xdg_open = shutil.which('xdg-open')
    if xdg_open:
      subprocess.run((xdg_open, results_file_path), stderr=subprocess.DEVNULL)
    else:
      webbrowser.open(results_file_path)
else:
  results_file.seek(0)
  print('\n\n\n -= Results File Contents =-\n' + results_file.read().decode())

sys.exit(1 if return_code is None else return_code)
