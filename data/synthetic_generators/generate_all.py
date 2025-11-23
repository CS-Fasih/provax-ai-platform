"""
Unified synthetic data generator for all modules.
"""

import subprocess
import sys
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='Generate synthetic data for all modules')
    parser.add_argument('--num-samples', type=int, default=500, help='Samples per module')
    parser.add_argument('--modules', nargs='+', 
                       default=['structure', 'paint', 'glass', 'interior'],
                       help='Modules to generate data for')
    args = parser.parse_args()
    
    print("=" * 50)
    print("PROVAX Synthetic Data Generator")
    print("=" * 50)
    
    for module in args.modules:
        print(f"\n→ Generating {args.num_samples} samples for {module} module...")
        
        generator_script = Path(__file__).parent / f"{module}_gen.py"
        
        if generator_script.exists():
            cmd = [
                sys.executable,
                str(generator_script),
                '--num-samples', str(args.num_samples),
                '--output-dir', f'./data/{module}/synthetic'
            ]
            
            result = subprocess.run(cmd, capture_output=False)
            
            if result.returncode == 0:
                print(f"✓ {module} data generation complete")
            else:
                print(f"✗ {module} data generation failed")
        else:
            print(f"⚠ Generator not found: {generator_script}")
            # Create simple placeholder
            print(f"  Creating placeholder data structure for {module}...")
            placeholder_dir = Path(f'./data/{module}/synthetic')
            (placeholder_dir / 'images').mkdir(parents=True, exist_ok=True)
            (placeholder_dir / 'annotations').mkdir(parents=True, exist_ok=True)
            
            # Create README
            with open(placeholder_dir / 'README.md', 'w') as f:
                f.write(f"# {module.title()} Synthetic Data\n\n")
                f.write(f"Placeholder for {module} module synthetic data.\n")
                f.write(f"Implement {module}_gen.py to generate samples.\n")
    
    print("\n" + "=" * 50)
    print("Data generation complete!")
    print("=" * 50)
    print("\nNext steps:")
    print("1. Review generated data in ./data/*/synthetic/")
    print("2. Train models: ./run_train.sh --module <name> --epochs 30")
    print("3. Evaluate: python scripts/run_evaluation.py")

if __name__ == '__main__':
    main()
