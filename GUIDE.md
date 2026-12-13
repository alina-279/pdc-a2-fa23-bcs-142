# PDC Assignment 2 guide: Alina Hassan, FA23-BCS-142

Replace KUSER (Kaggle username), DUSER (Docker Hub username), GUSER (GitHub username) and VM_IP with your own. Use your own accounts, tokens and VM, and train your own model.

| Item | Value |
| --- | --- |
| Split seed | 2054211031 |
| GitHub repo | pdc-a2-fa23-bcs-142 |
| Docker Hub repo | fa23-bcs-142-food101 |
| Kaggle datasets | fa23-bcs-142-batch, fa23-bcs-142-checkpoint |

## 1. Accounts
- Kaggle: verify your phone (needed for GPU and internet), then create an API token.
- Docker Hub: public repo fa23-bcs-142-food101 and a Read and Write access token.
- GitHub and a cloud account. Never commit a token.

## 2. Repository
Replace YOUR_KAGGLE_USERNAME in kaggle/kernel-metadata.json and jenkins_build.sh. Then, inside the project folder:

    git init -b main
    git add .
    git commit -m "Initial project"
    git remote add origin https://github.com/GUSER/pdc-a2-fa23-bcs-142.git
    git push -u origin main

Create the empty repo on GitHub first and invite qasimalik@gmail.com as a collaborator.

## 3. Split (Kaggle notebook)
Add the input dansbecker/food-101 and run step3_cell.py in one cell. It handles the broken zip inside the zip. Expect train=70700 test=20200. Download train.txt and test.txt into data/, commit and push.

## 4. Kaggle datasets (your computer, Git Bash or Terminal, in the folder that contains the project)

    pip install -U kaggle
    export KAGGLE_API_TOKEN=your_token
    for n in batch checkpoint; do
      mkdir -p seed/$n && echo placeholder > seed/$n/README.txt
      printf '{"title":"%s","id":"KUSER/%s","licenses":[{"name":"CC0-1.0"}]}' fa23-bcs-142-$n fa23-bcs-142-$n > seed/$n/dataset-metadata.json
      kaggle datasets create -p seed/$n
    done

Wait until `kaggle datasets status KUSER/fa23-bcs-142-batch` says ready.

## 5. First training run (about an hour)

    kaggle kernels push -p pdc-a2-fa23-bcs-142/kaggle --accelerator NvidiaTeslaT4
    kaggle kernels status KUSER/fa23-bcs-142-train

In the log check: GPU count 2, the SPEEDUP line, accuracy at least 0.70, train_minutes between 30 and 90 (change EPOCHS_FIRST within 15 to 20 if not). When complete, save the checkpoint:

    kaggle kernels output KUSER/fa23-bcs-142-train -p first_run
    mkdir ckpt
    cp first_run/model.pt first_run/metrics.json seed/checkpoint/dataset-metadata.json ckpt/
    kaggle datasets version -p ckpt -m "first model"

## 6. Cloud VM
Ubuntu 24.04, 30 GB disk, at least 4 GB RAM (new AWS accounts: c7i-flex.large or m7i-flex.large). Open port 22 to your IP, and 8000 and 8080 to all. Attach an Elastic IP. Watch your credits, the VM must stay up until grading ends.

    sudo apt update
    sudo apt install -y docker.io git jq curl python3-venv fontconfig openjdk-21-jre
    sudo mkdir -p /etc/apt/keyrings
    sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
    echo 'deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/' | sudo tee /etc/apt/sources.list.d/jenkins.list
    sudo apt update && sudo apt install -y jenkins
    sudo python3 -m venv /opt/kaggle && sudo /opt/kaggle/bin/pip install -U kaggle
    sudo usermod -aG docker jenkins
    sudo systemctl enable docker jenkins && sudo systemctl restart jenkins
    sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

## 7. First deploy, by hand, on the VM

    export KAGGLE_API_TOKEN=your_token
    git clone https://github.com/GUSER/pdc-a2-fa23-bcs-142.git && cd pdc-a2-fa23-bcs-142
    /opt/kaggle/bin/kaggle kernels output KUSER/fa23-bcs-142-train -p /tmp/first
    mkdir model && cp /tmp/first/model.pt /tmp/first/metrics.json model/
    IMG=DUSER/fa23-bcs-142-food101
    sudo docker build -t $IMG:latest -t $IMG:build-0 .
    sudo docker login -u DUSER
    sudo docker push $IMG:build-0 && sudo docker push $IMG:latest
    sudo docker run -d --name food101 --restart always -p 8000:8000 $IMG:latest
    curl http://localhost:8000/accuracy

Then run tools/check_api.py in the Kaggle notebook: `!python check_api.py http://VM_IP:8000 test.txt {FOOD}`.

## 8. Jenkins (http://VM_IP:8080)
- Unlock with `sudo cat /var/lib/jenkins/secrets/initialAdminPassword`, install suggested plugins.
- Security: "Logged-in users can do anything", allow anonymous read access, keep user sign-up off.
- Credentials: Kaggle token as Secret text; Docker Hub username and token as Username with password.
- Freestyle project: your Git repo, branch */main, trigger "GitHub hook trigger for GITScm polling".
- Bindings: KAGGLE_API_TOKEN, DH_USER, DH_TOKEN. Paste jenkins_build.sh into Execute shell.
- Click Build Now once, then add the GitHub webhook http://VM_IP:8080/github-webhook/ (content type application/json).

## 9. Test the loop

    python tools/make_test_batch.py data/train.txt data/batch_test1.csv
    git add data/batch_test1.csv && git commit -m "self test" && git push

"model deployed" and "model rejected" are both correct. Never name a test batch batch_01.

## 10. Submit
- Fill in https://forms.gle/n4GBNzmZHY3wXANq5 and leave the VM running until grading ends.
- Report FA23-BCS-142.pdf, at most 6 pages, at least 8 screenshots, headings: Architecture, Jenkins, Dockerfile, Console log, Speedup.
- Read train.py and jenkins_build.sh so you can explain them.
