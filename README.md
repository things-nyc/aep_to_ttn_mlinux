# `aep_to_ttn_mlinux`

`aep_to_ttn_mlinux` is used to configure a MultiTech Conduit with AEP firmware that is in commissioning mode. It configures the Conduit for use with the [IthacaThings administration system](https://github.com/IthacaThings/ttn-multitech-cm) by Jeff Honig.

<!-- TOC depthfrom:2 updateonsave:true -->

- [Introduction](#introduction)
    - [Setup of local system prior to running](#setup-of-local-system-prior-to-running)
    - [Networking connection](#networking-connection)
        - [Using the main Ethernet adapter](#using-the-main-ethernet-adapter)
        - [Using USB Adapters](#using-usb-adapters)
- [Set up this script with uv](#set-up-this-script-with-uv)
- [Set up an AEP Conduit](#set-up-an-aep-conduit)
- [Appendix: Setting up VRFs to allow configuring gateways in parallel](#appendix-setting-up-vrfs-to-allow-configuring-gateways-in-parallel)

<!-- /TOC -->

## Introduction

The steps in the process are as follows.  All are automated.

### Setup of local system prior to running

Look at the gateways you went to configure. The supported models are MTCDT 200 series ("blue boxes") and the MTCAP series ("white boxes").

Download the mLinux firmware image(s) you need and put them in a convenient directory. On Linux, `/tmp` is a particularly convenient place, because that's where the script looks.  At time of writing, the images could be downloaded with the following commands:

```bash
# change to wherever you want to put the images. /tmp is convenient but
# is reset after each boot.
cd /tmp

# get the MTCDT images
wget https://ttni.tech/mlinux/images/mtcdt/5.3.31/ttni-base-image-mtcdt-upgrade.bin
# get the MTCAP image
wget https://ttni.tech/mlinux/images/mtcap/5.3.31/ttni-base-image-mtcap-upgrade.bin
```

### Networking connection

If you're willing to hack on your main Ethernet connection of your computer, see [the very next section](#using-the-main-ethernet-adapter). Otherwise if you want to configure lots of devices at once, skip down to ["Using USB Adapters"](#using-usb-adapters).

#### Using the main Ethernet adapter

You must remove the main Ethernet adapter from Ubunu Network Manager's scope of control, because it will try to automatically mess things up while you're trying to use the adapter in a special pre-determined way.

1. Disconnect the Ethernet cable from your Ethernet port.
2. Get the name of your Ethernet adapter using `ifconfig`. It will usually be something like `enp0s025`. You can also use `nmcli device status`, which will show it as a managed adapter in the `unconnected` state. For example:

    ```bash
    $ nmcli device status
    VICE   TYPE      STATE                   CONNECTION
    wlp3s0   wifi      connected               WeWorkGuest
    lo       loopback  connected (externally)  lo
    docker0  bridge    connected (externally)  docker0
    enp0s25  ethernet  unavailable             --
    $
    ```

   The word `unavailable` is your signal that the adapter is *managed*, but not *connected*.  We want it to say `unmanaged`, and we do this in the following steps.

3. Create a file `/etc/NetworkManager/conf.d/99-unmanaged-enp0s25.conf`.  The name is somewhat arbitrary, although it must end with `.conf`. The `99-` has to do with the order of processing by Network Manager; the rest of the name `unmanaged-enp0s25` is intended to remind us of the contents and purpose of the file, that is "make enp0s25 unmanaged". The file must contain:

    ```ini
    [keyfile]
    unmanaged-devices=interface-name:enp0s25
    ```

   You will need to change `enp0s25` to match the name of the Ethernet adapter on your machine. Nothing else should be changed in this file.

4. Change the ownership and permissions of the file you just created.

   ```bash
   # change owner to root
   $ sudo chown root /etc/NetworkManager/conf.d/99-unmanaged-enp0s25.conf

   # change permissions:
   #   "read/write by owner"
   #   "read-only for everyone else"
   $ sudo chmod 644 /etc/NetworkManager/conf.d/99-unmanaged-enp0s25.conf
   ```

5. Restart network manager:

    ```bash
    sudo systemctl reload NetworkManager
    ```

6. Verify using `nmcli`, as shown below.

    ```console
    $ nmcli device status
    DEVICE           TYPE      STATE                   CONNECTION
    wlp3s0           wifi      connected               1140 Office Suites
    lo               loopback  connected (externally)  lo
    enp0s25          ethernet  unmanged                --
    ```

7. Manually set the IPv4 address of the Ethernet adapter using `ifconfig`.

    ```bash
    sudo ifconfig enp0s25 inet 192.168.2.200 netmask 255.255.255.0
    ```

   Again, change `enp0s25` to match whatever name Linux uses for your Ethernet adapter.

#### Using USB Adapters

We assume use of USB Ethernet adapters, so (1) you must attach at least one, and (2) you need to remove them from Network Manager's scope of control.

We follow instructions from [Redhat](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html/configuring_and_managing_networking/configuring-networkmanager-to-ignore-certain-devices_configuring-and-managing-networking#configuring-networkmanager-to-ignore-certain-devices_configuring-and-managing-networking).

We match the adapters by the OUI in their interface names, so that other adapters stay managed. Our ASIX-based adapters have OUI `000ec6` (names `enx000ec6*`); MCCI's Plugable adapters have OUI `8cae4c` (names `enx8cae4c*`). List one pattern per kind of adapter you use, separated by `;`.

1. Create a file `/etc/NetworkManager/conf.d/99-unmanaged-usb-nics.conf`, owned by root with mode 644, containing:

    ```ini
    [keyfile]
    unmanaged-devices=interface-name:enx000ec6*;interface-name:enx8cae4c*
    ```

   The name must end in `.conf`; Network Manager ignores other files in `conf.d`.

2. Restart network manager:

    ```bash
    sudo systemctl reload NetworkManager
    ```

3. Verify using `nmcli`, as shown below.

    ```console
    $ nmcli device status
    DEVICE           TYPE      STATE                   CONNECTION
    wlp3s0           wifi      connected               1140 Office Suites
    lo               loopback  connected (externally)  lo
    enp0s25          ethernet  unavailable             --
    enx000ec645f41e  ethernet  unmanaged               --
    enx000ec64601bc  ethernet  unmanaged               --
    enx000ec64601f0  ethernet  unmanaged               --
    enx000ec6460681  ethernet  unmanaged               --
    enx000ec646073d  ethernet  unmanaged               --
    enx000ec646174d  ethernet  unmanaged               --
    enx000ec6461879  ethernet  unmanaged               --
    enx000ec683120d  ethernet  unmanaged               --
    $ # note the "unmanaged"   ^^^^^^^^^
    ```

   If an adapter still isn't `unmanaged`, you can release it by hand until the next reboot:

    ```bash
    sudo nmcli device set enx8cae4ce9ac94 managed no
    ```

4. Network Manager no longer brings unmanaged adapters up, so bring each one up yourself (here, three Plugable adapters):

    ```bash
    for i in enx8cae4ce9ac8b enx8cae4ce9ac94 enx8cae4ce9ac97; do
      sudo ip link set $i up
    done
    ```

   `ip -br link` then shows `LOWER_UP` on the adapter with a gateway connected.

Connect a gateway via Ethernet to a USB NIC. For the USB NICs I use, I have the addresses printed on the side; but most NICs have the address somewhere on the manufacturer's label.

In this case, the adapter is labeled `00-0e-c6-46-17-4d`, which means that the corresponding Linux name is `enx000ec646174d`.

We manually set the IPv4 address of that NIC using `ifconfig`.

```bash
sudo ifconfig enx000ec646174d inet 192.168.2.200 netmask 255.255.255.0
```

If you want to set up multiple gateways concurrently, you can do so using VRF; see below.

## Set up this script with uv

This needs [uv](https://docs.astral.sh/uv/getting-started/installation/); uv fetches a suitable Python (3.11 or later) if the system doesn't have one.

```bash
# get a copy of the Git repo
# you can use https://github.com/things-nyc/aep_to_ttn_mlinux
# if you just want a quick copy w/o logging into github.
git clone git@github.com:things-nyc/aep_to_ttn_mlinux
cd aep_to_ttn_mlinux

# create .venv and install the dependencies listed in uv.lock
uv sync
```

`make venv` runs `uv sync`. `make build` puts a wheel and source archive in `dist`.

To install the program as a command outside this directory:

```bash
uv tool install git+https://github.com/things-nyc/aep_to_ttn_mlinux
```

Make sure the script is functional:

```bash
$ uv run aep_to_ttn_mlinux --help
usage: aep_to_ttn_mlinux [-h] [-d] [--nodebug] [-v] [-n] [--version]
                         [--username USERNAME] [--password PASSWORD]
                         [--env-file ENV_FILE] [--address ADDRESS] [-f]
                         [--skip-password] [--product-type PRODUCT_TYPE]
                         [--product-id PRODUCT_ID] [--image IMAGE_FILE]
                         [--reboot_time REBOOT_TIME]

Download TTN mLinux to Conduit AEP using the commissioning API and ssh. If the
Conduit has not already been given an administrative login and password, this
script will set them (using the values of --username and --password). The
script then uses the commissioning API to enable SSH (if not already enabled.)
When enabling ssh, a reboot is forced, and the script waits for the reboot to
complete. Then the script uses ssh to download the appropriate image for the
Conduit being configured. Finally, the script triggers a firmware update. The
script does not wait for the firmware update to complete.

options:
  -h, --help            show this help message and exit
  --version             Print version and exit.

Debugging options:
  -d, --debug           Print debugging messages.
  --nodebug             Do not print debugging messages.
  -v, --verbose         Print verbose messages.
  -n, --noop, --dry-run
                        Don't make changes, just list what we are going to do.

Configuration options:
  --username, --user, -U USERNAME
                        Username to use to connect (default mtadm).
  --password, --pass, -P PASSWORD
                        Password to use to connect. Shell history and ps show
                        a password given here; instead, set AEP_PASSWORD in
                        the environment or in the --env-file, or leave it out
                        and type it at the prompt.
  --env-file ENV_FILE   File of KEY=VALUE lines to read AEP_PASSWORD from;
                        group and others must have no access to it (default
                        ~/.config/aep_to_ttn_mlinux/env).
  --address, -A ADDRESS
                        IP address of the conduit being commissioned (default
                        192.168.2.1).
  -f, --force           Forcibly update the ssh settings and reboot the
                        Conduit, even if already set.
  --skip-password, -S   Assume username and password are already set in the
                        Conduit.
  --product-type PRODUCT_TYPE
                        Default product type, normally mtcdt or mtcap;
                        default: read from device. If specified, and the
                        discovered product type doesn't match, the script will
                        abort.
  --product-id PRODUCT_ID
                        Full product ID, normally mctdt-l4n1-247a or similar;
                        default: read from device. If specified, and the
                        discovered product ID doesn't match, the script will
                        abort.
  --image IMAGE_FILE    Path to mLinux image to be downloaded; use
                        {product_type} to insert the product type dynamically.
                        (Default: /tmp/ttni-base-
                        image-{product_type}-upgrade.bin)
  --reboot_time REBOOT_TIME
                        How long to wait for reboots, in seconds (default
                        600).
```

## Set up an AEP Conduit

Repeat this section for each gateway you wish to configure.

Boot up the AEP gateway, and connect its networking port directly to your Ethernet adapter.

Wait for boot up to finish, otherwise the next command is going to fail. (You can tell it's done just by running the script and watching for success; or by watching the status lights. On "blue box" Conduits you can also connect to the serial console and watch it boot up.)

```bash
uv run aep_to_ttn_mlinux --verbose
```

The script asks for the password, without echoing it. Note that AEP wants a password containing lower case letters, digits, and punctuation.

To run without a prompt, put the password in `~/.config/aep_to_ttn_mlinux/env` (under `$XDG_CONFIG_HOME` if that is set; another file with `--env-file`). The script refuses the file if group or others have any access to it. To create it (the `read` prompts for the password without echoing it):

```bash
mkdir -p ~/.config/aep_to_ttn_mlinux && \
read -rsp 'AEP password: ' P && echo && \
( umask 077; printf "AEP_PASSWORD='%s'\n" "$P" \
  > ~/.config/aep_to_ttn_mlinux/env ); unset P
```

The script takes the first password it finds: `--password`, then `AEP_PASSWORD` in the environment, then `AEP_PASSWORD` in the file, then the prompt. Avoid `--password`: shell history and `ps` show it.

If the Conduit has not already been given an administrative login and password, this script will set them (using the values of `--username` and `--password`).

However, if the AEP Conduit *has* already been given an administrative login and password (for example via web UI or by running a manual provisioning procedure), the values given on the command line must match the values that have been set in the Conduit. (Under some circumstances, if an SSH key has already been loaded into the Conduit, the password won't be used, but best to keep things matched up.)

The script then uses the AEP commissioning API to enable SSH (if not already enabled.) When enabling ssh, a reboot is forced, and the script waits for the reboot to complete.

Then the script uses ssh to download the appropriate mLinux image for the Conduit being configured.

Finally, the script triggers a firmware update, which changes the Conduit from an "AES Conduit" to an "mLinux Conduit". After the reboot, the "AES Conduit" login info is lost, but you instead can use the TTN NY "mLinux Conduit" login and password.

The script does not wait for the firmware update to complete.

Thus, you'll normally observe two reboots of the Conduit -- the first time to enable SSH, and the second time to do the firmware update.

## Appendix: Setting up VRFs to allow configuring gateways in parallel

This is really advanced, and if you don't understand this section, you can safely ignore it.

We relied on this [Redhat documentation](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_and_managing_networking/reusing-the-same-ip-address-on-different-interfaces_configuring-and-managing-networking#temporarily-reusing-the-same-ip-address-on-different-interfaces_reusing-the-same-ip-address-on-different-interfaces) to help figure out how to do this.

```bash
# set up VRFs
sudo ip link add vrf-usb1 type vrf table 10
sudo ip link set dev vrf-usb1 up
sudo route add table 10 unreacable default metric 4278198272
sudo route add table 10 unreachable default metric 4278198272

sudo ip link add vrf-usb2 type vrf table 11
sudo ip link set dev vrf-usb2 up
sudo ip route add table 10 unreachable default metric 4278198272
sudo ip route add table 11 unreachable default metric 4278198272

# .. and so forth.

# then put each USB interface into its own VRF
sudo ip link set dev enx000ec646174d master vrf-usb1
# ...

# show what is up (example).
sudo ip -d link show master vrf-usb1
sudo ip -d link show vrf vrf-usb1
sudo ip neigh show vrf vrf-usb1
sudo ip addr show vrf vrf-usb1

# demo that we can't reach a Conduit normally
ssh mtadm@192.168.2.1

# demo that we *can* reach it with ip vrf exec
sudo ip vrf exec vrf-usb1 ssh mtadm@192.168.2.1

# run the provisioning script
# (sudo -u runs it as you, so uv and ~/.config/aep_to_ttn_mlinux are yours)
sudo ip vrf exec vrf-usb1 sudo -u "$USER" "$(command -v uv)" run aep_to_ttn_mlinux --verbose
```
