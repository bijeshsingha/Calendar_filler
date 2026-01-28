import json

file_path = 'parsed_output.json'

try:
    with open(file_path, 'r') as f:
        data = json.load(f)

    count = 0
    for event in data['events']:
        if event.get('course') == 'Gen AI Models':
            event['venue'] = 'ARR Block AI Lab'
            count += 1
    
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)
        
    print(f"Successfully updated {count} 'Gen AI Models' events.")

except Exception as e:
    print(f"Error: {e}")
