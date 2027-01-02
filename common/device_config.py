
import ujson
import urequests
import os


class DeviceConfig:

    def __init__(self, server, hardware_id):
        self.server = server.rstrip("/")
        self.hardware_id = hardware_id.lower()

        self.device_id = None
        self.config = {}
        self.version = 0

        self.config_file = "device_config.json"
        self.temp_file = "device_config.tmp"
        self.backup_file = "device_config.bak"

        self.load_config()

    def read_file(self, filename):
        with open(filename, "r") as f:
            data = ujson.load(f)

        if not isinstance(data, dict):
            raise ValueError("Invalid configuration file")

        version = data.get("version")
        config = data.get("config")
        device_id = data.get("device_id")

        if not isinstance(version, int):
            raise ValueError("Invalid configuration version")

        if not isinstance(config, dict):
            raise ValueError("Invalid configuration data")

        if device_id is not None and not isinstance(device_id, str):
            raise ValueError("Invalid device ID")

        return version, config, device_id


    def normalize_config(self, config):
        """Merge device overrides into the effective configuration."""

        config = dict(config)
        overrides = config.pop("overrides", {})

        if not isinstance(overrides, dict):
            raise ValueError("Invalid device overrides")

        def merge(base, override):
            result = dict(base)

            for key, value in override.items():
                if (key in result and
                        isinstance(result[key], dict) and
                        isinstance(value, dict)):
                    result[key] = merge(result[key], value)
                else:
                    result[key] = value

            return result

        return merge(config, overrides)


    def load_config(self):

        for filename in (
            self.config_file,
            self.backup_file
        ):
            try:
                version, config, device_id = self.read_file(filename)
                config = self.normalize_config(config)

                self.version = version
                self.config = config
                self.device_id = device_id

                print("Loaded configuration:", filename)
                print("Configuration version:", version)
                print("Device ID:", device_id)

                return True

            except Exception as e:
                print("Cannot load", filename, ":", e)

        self.version = 0
        self.config = {}
        self.device_id = None

        print("No saved configuration found")
        return False

    def save_config(self, version, config, device_id=None):

        if not isinstance(version, int):
            raise ValueError("Invalid configuration version")

        if not isinstance(config, dict):
            raise ValueError("Invalid configuration")

        if device_id is None:
            device_id = self.device_id

        if device_id is not None and not isinstance(device_id, str):
            raise ValueError("Invalid device ID")

        # Write the new configuration to a temporary file.

        with open(self.temp_file, "w") as f:
            ujson.dump({
                "version": version,
                "device_id": device_id,
                "config": config
            }, f)

        # Verify the temporary file.

        saved_version, saved_config, saved_device_id = self.read_file(
            self.temp_file
        )

        if (saved_version != version or
                saved_config != config or
                saved_device_id != device_id):
            raise ValueError("Temporary configuration verification failed")

        # Preserve the previous working configuration.

        try:
            os.remove(self.backup_file)
        except OSError:
            pass

        try:
            os.rename(self.config_file, self.backup_file)
        except OSError:
            pass

        try:
            os.rename(self.temp_file, self.config_file)

            # Verify the committed file.

            committed_version, committed_config, committed_device_id = (
                self.read_file(self.config_file)
            )

            if (committed_version != version or
                    committed_config != config or
                    committed_device_id != device_id):
                raise ValueError("Committed configuration verification failed")

        except Exception:

            # Restore the previous configuration if possible.

            try:
                os.remove(self.config_file)
            except OSError:
                pass

            try:
                os.rename(self.backup_file, self.config_file)
            except OSError:
                pass

            raise

        # Update running values only after successful commit.

        self.version = version
        self.config = config
        self.device_id = device_id

        print("Configuration saved:", version)
        print("Device ID:", self.device_id)

        return True
    def discover(self, python_version=None, software_version=None):

        url = "{}/api/v1/devices/{}/discover".format(
            self.server, self.hardware_id
        )

        payload = {
            "python_version": python_version,
            "software_version": software_version
        }

        response = None

        try:
            response = urequests.post(
                url,
                json=payload,
                timeout=5
            )

            if response.status_code != 200:
                print("Discovery failed:", response.status_code)
                return None

            data = response.json()

            device = data.get("device", {})

            if isinstance(device, dict):
                discovered_id = device.get("device_id")

                if isinstance(discovered_id, str) and discovered_id:
                    self.device_id = discovered_id
                    print("Discovered device ID:", self.device_id)

            return data

        except Exception as e:
            print("Discovery error:", e)
            return None

        finally:
            if response:
                response.close()

    def get_config(self, expected_version=None):

        url = "{}/api/v1/devices/{}/config".format(
            self.server, self.hardware_id
        )

        response = None

        try:
            response = urequests.get(url, timeout=5)

            if response.status_code != 200:
                print(
                    "Configuration download failed:",
                    response.status_code
                )
                return None

            data = response.json()

            new_config = data.get("config")
            new_version = data.get("version")
            new_device_id = data.get("device_id")

            if not isinstance(new_config, dict):
                raise ValueError("Invalid server configuration")

            new_config = self.normalize_config(new_config)

            if not isinstance(new_version, int):
                raise ValueError("Invalid server version")

            if new_device_id is not None:
                if not isinstance(new_device_id, str) or not new_device_id:
                    raise ValueError("Invalid server device ID")

            if (expected_version is not None and
                    new_version != expected_version):
                print("Server configuration changed during download")
                return None

            if new_version <= self.version:
                return None

            if new_device_id is None:
                new_device_id = self.device_id

            self.save_config(
                new_version,
                new_config,
                new_device_id
            )

            return self.config

        except Exception as e:
            print("Configuration download error:", e)
            return None

        finally:
            if response:
                response.close()

    def check(self, python_version=None, software_version=None):
        device_data = self.discover(
            python_version,
            software_version
        )

        if device_data is None:
            return False

        device = device_data.get("device", {})

        if not device.get("configured", False):
            print("Device has no assigned configuration")
            return False

        server_version = device.get("config_version")

        if not isinstance(server_version, int):
            print("Invalid server configuration version")
            return False

        if server_version == self.version:

            if self.device_id:
                try:
                    with open(self.config_file, "r") as f:
                        data = ujson.load(f)

                    if data.get("device_id") != self.device_id:
                        self.save_config(
                            self.version,
                            self.config,
                            self.device_id
                        )

                except Exception as e:
                    print("Could not persist device ID:", e)

            return False

        if server_version < self.version:
            print("Warning: server version older than local version")
            return False

        print(
            "Configuration change detected:",
            self.version,
            "->",
            server_version
        )

        config = self.get_config(server_version)

        if config is None:
            print("Configuration update failed; retaining old configuration")
            return False

        return True

    def get(self, key, default=None):
        return self.config.get(key, default)

    def get_nested(self, section, key, default=None):
        return self.config.get(section, {}).get(key, default)
