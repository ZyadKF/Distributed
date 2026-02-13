# Algorithme de Bully – ENSTA 2026 - Zyad KHALEF

## 1. But de l’algorithme

L’algorithme de Bully est un algorithme d’**élection de leader** dans un système distribué : il garantit que le processus ayant l’identifiant (ID) le plus élevé parmi les processus vivants devient coordinateur. [en.wikipedia](https://en.wikipedia.org/wiki/Bully_algorithm)

***

## 2. Hypothèses de fonctionnement

L’algorithme repose sur les hypothèses suivantes : [clweb.csa.iisc.ac](http://clweb.csa.iisc.ac.in/ashutosh/Bully_Report.pdf)

- Chaque processus a un ID unique, avec ordre total (par exemple 1 < 2 < 3 < …).  
- Chaque processus connaît les IDs de tous les autres.  
- Pannes de type crash-stop (pas de comportement byzantin).  
- Possibilité de détecter la panne du coordinateur (timeouts, ping/heartbeat).  
- Communication par messages fiables (pas de corruption, livraison éventuelle).

***

## 3. Idée générale de l’algorithme

Quand un processus détecte que le coordinateur ne répond plus, il lance une élection : [toshaligoel.github](https://toshaligoel.github.io/bully.html)

1. Il envoie un message `ELECTION` à tous les processus ayant un ID plus grand.  
2. Si aucun ne répond par `OK`, il se déclare coordinateur et envoie `COORDINATOR` à tous.  
3. Si au moins un plus grand répond (`OK`), ce dernier lance à son tour une élection.  
4. Au final, le plus grand ID vivant ne reçoit jamais de `OK` et s’autoproclame coordinateur en envoyant `COORDINATOR`.

***

## 4. Pseudo-code simplifié

```text
start_election():
    in_election ← vrai
    envoyer ELECTION à tous les j > id
    si aucun j > id :
        devenir_coordinateur()
    sinon :
        attendre OK pendant T1
        si aucun OK :
            devenir_coordinateur()
        sinon :
            attendre COORDINATOR pendant T2
            si pas de COORDINATOR :
                in_election ← faux
                start_election()

réception ELECTION(p):
    si p < id :
        envoyer OK à p
        si in_election = faux :
            start_election()

devenir_coordinateur():
    coordinator ← id
    in_election ← faux
    envoyer COORDINATOR(id) à tous

réception COORDINATOR(c):
    coordinator ← c
    in_election ← faux
```

***

## 5. Propriété de sûreté (un seul leader)

La sûreté « au plus un leader » est garantie car : [en.wikipedia](https://en.wikipedia.org/wiki/Bully_algorithm)

- Les IDs sont totalement ordonnés et seul le plus grand ID vivant peut terminer une élection sans recevoir de `OK`.  
- Tout processus de plus petit ID qui tente de devenir leader sera « dominé » par un plus grand qui répond `OK` et lance sa propre élection.  
- Après stabilisation (pas de nouvelles pannes, délais bornés), un unique processus correct (le plus grand ID vivant) est reconnu comme coordinateur par tous les autres.