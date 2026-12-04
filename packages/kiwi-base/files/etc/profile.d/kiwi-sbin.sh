# Kiwi Linux: put the sbin directories in every user's PATH (as Fedora and Arch do),
# so admin tools like kiwi-branch are found without typing /usr/sbin/.
case ":$PATH:" in
    *:/usr/sbin:*) ;;
    *) PATH="$PATH:/usr/local/sbin:/usr/sbin:/sbin"; export PATH ;;
esac
