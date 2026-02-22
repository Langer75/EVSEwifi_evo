Import("env")
import os
import subprocess

platform = env.PioPlatform()

if platform.name == "espressif32":
    partition_size = 0x30000  # 192KB from partitions.csv
    
    print("=" * 60)
    print("LittleFS Build Configuration:")
    print(f"  Partition size: {partition_size} bytes ({partition_size/1024:.0f} KB)")
    print("=" * 60)
    
    # Create a dummy SPIFFS builder that does nothing but succeeds
    def dummy_spiffs_builder(target, source, env):
        # Just create an empty file to satisfy PlatformIO
        spiffs_bin = str(target[0])
        with open(spiffs_bin, 'wb') as f:
            f.write(b'')
        print(f"Skipping SPIFFS (using LittleFS instead)")
        return None
    
    # Replace the SPIFFS builder with our dummy
    from SCons.Script import Builder
    env.Replace(
        BUILDERS={
            "DataToBin": Builder(
                action=dummy_spiffs_builder,
                suffix=".bin"
            )
        }
    )
    
    def build_littlefs(source, target, env):
        print("Building LittleFS image with mklittlefs...")
        
        # Find mklittlefs tool
        mklittlefs_path = None
        platformio_dir = os.path.expanduser("~/.platformio")
        if os.name == 'nt':  # Windows
            platformio_dir = os.path.expandvars("%USERPROFILE%\\.platformio")
        
        # Search for mklittlefs in packages
        packages_dir = os.path.join(platformio_dir, "packages")
        for root, dirs, files in os.walk(packages_dir):
            if "mklittlefs" in files or "mklittlefs.exe" in files:
                mklittlefs_path = os.path.join(root, "mklittlefs.exe" if os.name == 'nt' else "mklittlefs")
                break
        
        if not mklittlefs_path or not os.path.exists(mklittlefs_path):
            print("ERROR: mklittlefs not found!")
            return 1
        
        data_dir = os.path.join(env.subst("$PROJECT_DIR"), "data")
        output_file = os.path.join(env.subst("$BUILD_DIR"), "littlefs.bin")
        
        cmd = [
            mklittlefs_path,
            "-c", data_dir,
            "-p", "256",
            "-b", "4096",
            "-s", str(partition_size),
            output_file
        ]
        
        print(f"Running: {' '.join(cmd)}")
        result = subprocess.call(cmd)
        
        if result == 0:
            print(f"LittleFS image created: {output_file}")
        else:
            print(f"ERROR: mklittlefs failed with code {result}")
        
        return result
    
    # Override uploadfs to use littlefs.bin instead of spiffs.bin
    def upload_littlefs(source, target, env):
        print("Uploading LittleFS image...")
        littlefs_bin = os.path.join(env.subst("$BUILD_DIR"), "littlefs.bin")
        
        if not os.path.exists(littlefs_bin):
            print(f"ERROR: {littlefs_bin} not found! Run 'buildfs' first.")
            return 1
        
        # Get upload port
        upload_port = env.subst("$UPLOAD_PORT")
        if not upload_port or upload_port == "$UPLOAD_PORT":
            # Try to auto-detect
            try:
                import serial.tools.list_ports
                ports = list(serial.tools.list_ports.comports())
                if ports:
                    upload_port = ports[0].device
                    print(f"Auto-detected port: {upload_port}")
            except:
                print("ERROR: No upload port specified and auto-detection failed!")
                return 1
        
        # Find esptool.py in packages
        platformio_dir = os.path.expanduser("~/.platformio")
        if os.name == 'nt':  # Windows
            platformio_dir = os.path.expandvars("%USERPROFILE%\\.platformio")
        
        esptool_path = os.path.join(platformio_dir, "packages", "tool-esptoolpy", "esptool.py")
        if not os.path.exists(esptool_path):
            print(f"ERROR: esptool.py not found at {esptool_path}")
            return 1
        
        # Upload to partition offset 0x3D0000 (from partitions.csv)
        upload_cmd = [
            env.subst("$PYTHONEXE"),
            esptool_path,
            "--chip", "esp32",
            "--port", upload_port,
            "--baud", str(env.subst("$UPLOAD_SPEED")),
            "write_flash",
            "0x3D0000",  # Partition offset from partitions.csv
            littlefs_bin
        ]
        
        print(f"Running: {' '.join(upload_cmd)}")
        result = subprocess.call(upload_cmd)
        
        if result == 0:
            print("=" * 60)
            print("LittleFS upload complete!")
            print("=" * 60)
        else:
            print(f"ERROR: Upload failed with code {result}")
        
        # IMPORTANT: Return None to prevent further actions
        env.Exit(0)
    
    # Completely replace the buildfs and uploadfs targets
    # First, remove any existing buildfs/uploadfs aliases
    if "buildfs" in env.get("COMMAND_LINE_TARGETS", []):
        env.Replace(MKSPIFFSTOOL="")
    if "uploadfs" in env.get("COMMAND_LINE_TARGETS", []):
        env.Replace(MKSPIFFSTOOL="")
    
    env.AlwaysBuild(env.Alias("buildfs", None, build_littlefs))
    env.AlwaysBuild(env.Alias("uploadfs", None, upload_littlefs))
