# Atalho para o OpenJarvis instalado no Ubuntu (WSL2).
# A instalação nativa do Windows falhou no Rust; o servidor fica no Linux.
wsl -d Ubuntu -u igor -- /home/igor/.openjarvis/.venv/bin/jarvis @args
