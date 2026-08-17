import os
import zipfile

def create_submission_zip():
    print("Starting Day 45: Packaging final submission archive...")
    output_filename = 'N100_Intelligence_Platform_Final.zip'
    
    zipf = zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED)
    
    # We exclude these heavy/hidden folders so your zip file is easy to upload
    exclude_dirs = {'.venv', '__pycache__', '.pytest_cache', '.git', '.ruff_cache'}
    
    for root, dirs, files in os.walk('.'):
        # Modify dirs in-place to skip excluded directories
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        for file in files:
            if file == output_filename:
                continue
                
            file_path = os.path.join(root, file)
            arc_name = os.path.relpath(file_path, '.')
            zipf.write(file_path, arcname=arc_name)
            
    zipf.close()
    print(f"Success! {output_filename} created successfully.")

if __name__ == '__main__':
    create_submission_zip()