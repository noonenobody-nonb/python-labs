# PSAM (Password Security and Masks)

A Python-based utility script designed for user account simulation, administrative auditing, and password strength analysis.

---

## Features

* **User Management & Auditing (`task01`)**: 
  * Implements `UserAccount`, `Admin`, and `AuditLog` classes to track security events, user creation, and authentication status.
  * Includes robust email and password validation with proper exception handling.
  * Simulates secure login/logout sessions with IP logging.
* **Password Analysis (`task02`)**:
  * Parses wordlists to analyze password masks, average lengths, and weak passwords.
  * Provides statistical processing and reporting capabilities via command-line arguments.

---

## Requirements

Ensure you have your custom modules (`task01.py` and `task02.py`) in the same directory as `main.py`.

---

## Usage

The script can be executed in two modes: **Demo Mode** or **Analysis Mode**.

### 1. Demo Mode
Runs a predefined simulation showcasing the `Admin`, `UserAccount`, and `AuditLog` functionalities (including email validation and authentication attempts).

```
python main.py demo
```

### 2. Analysis Mode
Runs the password analyzer using a specified wordlist and configuration parameters.

```
python main.py -w <wordlist_path> -l <min_length> -tm <top_masks> -os <output_stats>
```

### Command-Line Arguments:

* -w, --wordlist: Path to the password wordlist file.
* -l, --min-length: Minimum password length to consider during analysis.
* -tm, --top-masks: Number of top masks to display/process.
* -os, --output-stats: Path to save the output statistics.

## Error handling
The application handles standard operational exceptions and will prompt a friendly warning (Введіть коректні аргументи) if invalid or missing arguments are provided during execution.