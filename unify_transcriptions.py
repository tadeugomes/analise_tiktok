import os

def unify_transcriptions(transcriptions_dir, output_file):
    """
    Unifies all .txt files in the transcriptions directory into a single file.
    
    Args:
        transcriptions_dir (str): Path to the directory containing transcription files
        output_file (str): Path to the output unified file
    """
    # Check if the transcriptions directory exists
    if not os.path.exists(transcriptions_dir):
        print(f"Error: Directory '{transcriptions_dir}' does not exist.")
        return
    
    # Get all .txt files in the directory
    txt_files = [f for f in os.listdir(transcriptions_dir) if f.endswith('.txt')]
    
    if not txt_files:
        print(f"No .txt files found in '{transcriptions_dir}'.")
        return
    
    # Sort files for consistent ordering
    txt_files.sort()
    
    print(f"Found {len(txt_files)} transcription files. Unifying...")
    
    # Open the output file for writing
    with open(output_file, 'w', encoding='utf-8') as outfile:
        for i, filename in enumerate(txt_files):
            file_path = os.path.join(transcriptions_dir, filename)
            
            # Write a separator header
            outfile.write(f"\n{'='*50}\n")
            outfile.write(f"Transcription from: {filename}\n")
            outfile.write(f"{'='*50}\n\n")
            
            # Read and write the content of each file
            try:
                with open(file_path, 'r', encoding='utf-8') as infile:
                    content = infile.read()
                    outfile.write(content)
                    # Add a newline at the end if the file doesn't end with one
                    if content and not content.endswith('\n'):
                        outfile.write('\n')
            except Exception as e:
                print(f"Error reading file '{filename}': {e}")
                outfile.write(f"[Error reading transcription file: {filename}]\n")
            
            # Progress indicator
            if (i + 1) % 50 == 0 or (i + 1) == len(txt_files):
                print(f"Processed {i + 1}/{len(txt_files)} files")
    
    print(f"Unified transcription saved to: {output_file}")

if __name__ == "__main__":
    # Define paths
    transcriptions_dir = os.path.join("videos", "transcriptions")
    output_file = "unified_transcriptions.txt"
    
    # Run the unification
    unify_transcriptions(transcriptions_dir, output_file)