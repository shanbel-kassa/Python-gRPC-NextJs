#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from dotenv import load_dotenv


load_dotenv() 


def main():
    """Run administrative tasks."""
    
    # Automatically set the port if 'runserver' is called without one ---
    if 'runserver' in sys.argv:
        # Check if a port argument (starting with a digit) is already provided
        port_is_present = any(arg.isdigit() for arg in sys.argv[2:])
        
        if not port_is_present:
            # If no port is specified, retrieve the value from the environment
            default_port = os.environ.get('DJANGO_HTTP_PORT')
            if default_port:
                # Inject the port into sys.argv so runserver uses it
                sys.argv.append(default_port)
    # --------------------------------------------------------------------------

    # os.environ.setdefault uses variables already loaded by load_dotenv()
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gateway.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
