import os, getpass

def should_publish(path):
  if not path.endswith('.txt'):
    return False



  with open(path, 'rb') as f:
    data = f.read().decode()

  if 'Traceback (' in data:
    return False

  if '(Pdb)' in data:
    return False

  if not data.strip().endswith('Return Code: 0'):
    return False

  if (os.path.sep + getpass.getuser() + os.path.sep) in data:
    return False

  return True
