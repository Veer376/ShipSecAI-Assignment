import sys
import os
import zlib
import hashlib


def main():
    
    # Helper to write any git object and return its sha
    def write_object(obj_type: str, content: bytes) -> str:
        data = f"{obj_type} {len(content)}\0".encode("utf-8") + content
        sha = hashlib.sha1(data).hexdigest()
        dir_path = f".git/objects/{sha[:2]}"
        file_path = f"{dir_path}/{sha[2:]}"
        if not os.path.exists(dir_path):
            os.mkdir(dir_path)
        if not os.path.exists(file_path):
            with open(file_path, "wb") as g:
                g.write(zlib.compress(data))
        return sha

    # Recursively write a tree for directory `path` and return its tree sha
    def write_tree_for_path(path: str = ".") -> str:
        entries = []
        for name in sorted(os.listdir(path)):
            if name == ".git":
                continue
            full_path = os.path.join(path, name)
            # files
            if os.path.isfile(full_path):
                with open(full_path, "rb") as f:
                    blob_data = f.read()
                blob_sha = write_object("blob", blob_data)
                mode = "100644"  # normal file
                entry = mode.encode("utf-8") + b" " + name.encode("utf-8") + b"\x00" + bytes.fromhex(blob_sha)
                entries.append(entry)
            # directories
            elif os.path.isdir(full_path):
                tree_sha = write_tree_for_path(full_path)
                mode = "40000"
                entry = mode.encode("utf-8") + b" " + name.encode("utf-8") + b"\x00" + bytes.fromhex(tree_sha)
                entries.append(entry)
            # ignore others (symlinks, etc.) for now
        tree_content = b"".join(entries)
        tree_sha = write_object("tree", tree_content)
        return tree_sha

    # Uncomment this block to pass the first stage
    #
    command = sys.argv[1]
    if command == "init":
        os.mkdir(".git")
        os.mkdir(".git/objects")
        os.mkdir(".git/refs")
        with open(".git/HEAD", "w") as f:
            f.write("ref: refs/heads/main\n")
        print("Initialized git directory")

    elif command == "cat-file" and sys.argv[2] == "-p":
        file = sys.argv[3]
        filename = f".git/objects/{file[0:2]}/{file[2:]}"
        with open(filename, "rb") as f:
            data = f.read()
            data = zlib.decompress(data)
            header_end = data.find(b"\x00")
            content = data[header_end + 1 :].strip()
            print(content.decode("utf-8"), end="")

    elif command == "hash-object":
        if sys.argv[2] == "-w":
            filename = sys.argv[3]
        else:
            filename = sys.argv[2]
        # get file content bin
        with open(filename, "rb") as f:
            data = f.read()
        out_data = f"blob {len(data)}\0".encode("utf-8") + data
        hash = hashlib.sha1(out_data).hexdigest()
        new_dir = hash[0:2]
        new_path = f".git/objects/{new_dir}/{hash[2:]}"
        out_data_compressed = zlib.compress(out_data)
        if sys.argv[2] == "-w":
            if not os.path.exists(f".git/objects/{hash[0:2]}"):
                os.mkdir(f".git/objects/{hash[0:2]}")
            with open(new_path, "wb") as g:
                g.write(out_data_compressed)
        print(hash)

    elif command == "ls-tree":
        if sys.argv[2] != "--name-only":
            raise RuntimeError(f"Unknown flag {sys.argv[2]}")
        hash = sys.argv[3]
        with open(f".git/objects/{hash[:2]}/{hash[2:]}", "rb") as f:
            data = zlib.decompress(f.read())
            _, tree_data = data.split(b"\x00", maxsplit=1)
            while tree_data:
                mode, tree_data = tree_data.split(b"\x00", maxsplit=1)
                _, name = mode.split()
                print(name.decode("utf-8"))
                tree_data = tree_data[20:]
    elif command == "write-tree":
        tree_sha = write_tree_for_path(".")
        print(tree_sha)

    else:
        raise RuntimeError(f"Unknown command #{command}")


if __name__ == "__main__":
    main()
