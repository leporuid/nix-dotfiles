if status is-interactive
    # Export environment markers so child shells know an ancestor is Fish
    set -gx IN_FISH_SHELL 1
    set -gx FISH_VERSION $FISH_VERSION

    if test "$TERM" = dumb
        function fish_prompt
            echo '$ '
        end

        function fish_right_prompt
        end
        function fish_greeting
        end
        function fish_title
        end
        return
    end

    # Source interactive integrations
    function __source
        if type -q $argv[1]
            $argv | source
        end
    end
    __source starship init fish
    __source zoxide init fish
    if not set -q __DIRENV_INSTANT_HOOKED
        __source direnv hook fish
    end
    __source fzf --fish
    __source atuin init fish --disable-ctrl-r --disable-up-arrow --disable-ai
    if functions -q _atuin_search
        bind alt-r _atuin_search
    end

    functions -e __source

    if type -q starship
        # Define what the prompt looks like after pressing Enter
        set -g fish_greeting ""
        function starship_transient_prompt_func
            starship module character
        end

        # Enable Starship's native transience (skip in simple terminals)
        if not test -n "$FISH_SIMPLE_TERM"
            enable_transience
        end
    end
end
