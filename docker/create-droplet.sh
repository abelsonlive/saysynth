doctl compute droplet create saysynth-docker-osx \
  --size s-4vcpu-8gb \
  --image ubuntu-24-04-x64 \
  --region nyc3 \
  --enable-monitoring \
  --enable-ipv6 \
  --ssh-keys 51672487 \
  --tag-names saysynth,docker-osx \
  --format ID,Name,PublicIPv4,Status,Region
