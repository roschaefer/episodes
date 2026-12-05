---
title: "KI-Agenten und Abhängigkeiten"
description: "Ein KI-Agent mit dem Quellcode der Abhängigkeiten liest die Version, die ihr baut, nicht eine, an die er sich erinnert. Er kann eine Abhängigkeit an Ort und Stelle reparieren. Und was eine Abhängigkeit ihm sagt, kommt mit jedem Update."
topics: [git]
question: "Lasst ihr einen Agenten den Code eurer Abhängigkeiten lesen? Was prüft ihr, bevor er es tut?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

Ein KI-Agent, der an eurer App arbeitet, braucht die API einer Abhängigkeit. Ohne ihren Quellcode verlässt er sich auf das, was er im Training gelernt hat, vielleicht aus einer anderen Version, oder er sucht im Web. Mit dem Quellcode im Checkout liest er die Version, die ihr baut.

Das geht auch ohne Netz, in einer Sandbox. Und es muss getrackt sein: Viele Agenten suchen mit Werkzeugen wie ripgrep, die überspringen, was die `.gitignore` ignoriert. Für sie gibt es einen `node_modules`-Ordner nicht. Ein Splice ist getrackt, also gibt es ihn.

Findet der Agent einen Bug in der Abhängigkeit, kann er ihn an Ort und Stelle beheben, mit eurer App testen, und der Fix geht mit einem Push des Splices upstream, reviewt wie jede andere Änderung:

```console untested
$ git splice push vendor/c
```

## Kommentare sind auch Input

Es gibt einen Haken. Die Kommentare und die Doku der Abhängigkeit werden Teil dessen, was der Agent liest. Text, der für ein Modell geschrieben ist, eine Prompt Injection, kommt mit jedem Update. Das Review aus der vorigen Folge ist also nicht nur für Menschen: Der Diff eines Updates ist auch das, was eure Agenten als Nächstes lesen.
