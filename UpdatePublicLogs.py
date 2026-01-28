import os, shutil, subprocess
from PublishingRules import should_publish

private_logs_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'Logs')
public_logs_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'PublicLogs')

def get_mtimes(path):
  mtimes = {}
  with os.scandir(path) as it:
    for entry in it:
      mtimes[entry.path] = entry.stat().st_mtime
  return mtimes

def main():
  if not os.path.isdir(private_logs_dir) or not os.path.isdir(public_logs_dir):
    return

  private_mtimes = get_mtimes(private_logs_dir)
  public_mtimes = get_mtimes(public_logs_dir)

  # Remove files from public that have already been deleted from private
  for path in (set(map(os.path.basename, public_mtimes.keys())) - set(map(os.path.basename, private_mtimes.keys()))):
    os.remove(os.path.join(public_logs_dir, path))

  last_update = max(public_mtimes.values(), default=-1)

  for path, mtime in private_mtimes.items():
    if mtime >= last_update and should_publish(path):
      shutil.copy2(path, os.path.join(public_logs_dir, os.path.basename(path)))

  if prbsync := shutil.which('prbsync'):
    print('')
    subprocess.check_call(('prbsync', 'silent_auto'))

if __name__ == '__main__':
  main()
