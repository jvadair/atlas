sudo apt install portaudio19-dev libportaudio2 ffmpeg libavcodec-extra vlc
pip3 install -r requirements.txt
echo 'kernel.apparmor_restrict_unprivileged_userns=0' | sudo tee /etc/sysctl.d/60-userns.conf
sudo sysctl --system
