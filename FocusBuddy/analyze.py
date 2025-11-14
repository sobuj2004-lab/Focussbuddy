import pandas as pd

def analyze_focus_log(file_path):
    """
    This function analyzes the data from a focus_log.csv file.
    """
    try:
        # Load the CSV file into a pandas DataFrame
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found.")
        print("Please make sure your CSV file and this script are in the same folder.")
        return

    # --- METRIC CALCULATIONS START ---

    # 1. Total Session Duration (in seconds)
    total_seconds = len(df)
    if total_seconds == 0:
        print("The CSV file is empty. Cannot perform analysis.")
        return

    # 2. Total Focused and Not Focused Time
    status_counts = df['Status'].value_counts()
    focused_seconds = status_counts.get('Focused', 0)
    not_focused_seconds = status_counts.get('Not Focused', 0)

    # 3. Focus Percentage (%)
    focus_percentage = (focused_seconds / total_seconds) * 100

    # 4. Number of Distraction Events
    # A distraction event occurs when the status changes from 'Focused' to 'Not Focused'
    df['prev_status'] = df['Status'].shift(1)
    distraction_events = ((df['Status'] == 'Not Focused') & (df['prev_status'] == 'Focused')).sum()

    # 5. Average Focus Session Length
    # A new focus session begins when the status changes from 'Not Focused' to 'Focused'
    new_focus_sessions = ((df['Status'] == 'Focused') & (df['prev_status'] == 'Not Focused')).sum()
    
    # If the session starts with 'Focused', we need to count that as the first session
    if not df.empty and df['Status'].iloc[0] == 'Focused':
        total_focus_sessions = new_focus_sessions + 1
    else:
        total_focus_sessions = new_focus_sessions
        
    if total_focus_sessions > 0:
        avg_focus_length = focused_seconds / total_focus_sessions
    else:
        avg_focus_length = 0

    # --- DISPLAY RESULTS ---
    
    print("-" * 40)
    print("      Focus Session Analysis Results")
    print("-" * 40)
    print(f"Total Session Duration: {total_seconds / 60:.2f} minutes ({total_seconds} seconds)")
    print(f"Total Focused Time:     {focused_seconds} seconds")
    print(f"Total Not Focused Time: {not_focused_seconds} seconds")
    print(f"Focus Percentage:       {focus_percentage:.2f}%")
    print("-" * 40)
    print(f"Number of Distraction Events: {distraction_events}")
    print(f"Average Focus Session Length: {avg_focus_length:.2f} seconds")
    print("-" * 40)


# --- RUN THE SCRIPT ---

# Provide the name of your CSV file here
csv_file_name = 'focus_log.csv'

# Call the function to start the analysis
analyze_focus_log(csv_file_name)