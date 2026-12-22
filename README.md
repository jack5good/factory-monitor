# factory-monitor

工場の機械の稼働状況を記録し、ブラウザで一覧表示するWebアプリです。
アプリそのものより、**AWS上に載せて、Terraformで作り直せるようにし、異常を通知するところまで**を自分の手で作ることを目的にしています。

![構成図](docs/architecture.png)

## 何ができるか

- 機械（またはシミュレーター）が、JSONで稼働データを送る（`POST /api/records`）
- 人は、画面で一覧を見る・絞り込むだけ（人が手入力で登録しない）
- AWS上では、アプリが止まったらメールで通知される

### 画面

![アプリの画面](docs/screenshot.png)

## 使っている技術

| 分類 | 内容 |
|---|---|
| アプリ | Python / FastAPI / Jinja2 |
| DB | PostgreSQL（ローカルはコンテナ、AWSではRDS） |
| コンテナ | Docker / Docker Compose |
| AWS | ECR、ECS Fargate、ALB、RDS、Secrets Manager、CloudWatch、SNS |
| IaC | Terraform（stateはS3に保存） |
| 開発環境 | VirtualBox上のRocky Linux、Git / GitHub |

## 構成の考え方

- **ALB → アプリ → DB の3段**にして、DBはインターネットから直接つながらないようにしました。
- **セキュリティグループ**で、通信の入口を絞っています。
  - ALB：自宅のIPからのHTTP(80)だけ許可
  - アプリ：ALBからの8000番だけ許可
  - DB：アプリからの5432番だけ許可（外への通信は許可しない）
- DBのパスワードは、Terraformで自動生成して**Secrets Manager**に入れ、アプリのタスク定義から参照します。コードやGitには書いていません。
- アプリは**状態を持たない**（データはすべてDB）ので、`app_count` を増やすだけで台数を増やせます。
- **CloudWatchアラーム**で、ALBの正常なアプリ数が0になったら、SNS経由でメールを送ります。

## フォルダ構成

```
app/             FastAPIアプリ（main.py、templates/）
tools/           稼働データを送るシミュレーター
terraform/       AWSの構成（VPC、ALB、ECS、RDS、監視）
docs/            構成図
Dockerfile
docker-compose.yml
```

## ローカルで動かす

```bash
git clone https://github.com/jack5good/factory-monitor.git
cd factory-monitor
cp .env.example .env   # パスワードなどを自分用に書きかえる
docker compose up --build
```

ブラウザで `http://localhost:8000` を開きます。
別の画面で、シミュレーターを動かすと、3秒ごとにデータが増えます。

```bash
python3 tools/simulator.py
```

## AWSに載せる（Terraform）

事前に、ECRにイメージをpushしておきます。

```bash
cd terraform
terraform init -backend-config=backend.hcl
terraform plan
terraform apply
terraform output -raw app_url
```

- `terraform.tfvars`（自宅IP、通知先メール）と `backend.hcl`（S3バケット名）は、**公開しないためGitに入れていません**。
- 使い終わったら、課金を止めるために `terraform destroy` で全部消します。

## 自動デプロイ（GitHub Actions）

`main` ブランチで `app/`、`Dockerfile`、`requirements.txt` を変更して push すると、GitHub Actions（`.github/workflows/deploy.yml`）が動き、イメージのビルド、ECRへの push、ECSサービスの更新までを自動で行います。

- **認証はOIDC**：AWSのアクセスキーをGitHubに保存せず、実行のたびに、短時間だけ使える権限（IAMロール）を借りる
- **最小権限**：ロールに許可したのは、ECRへのイメージ送信と、ECSサービスの更新だけ
- **信頼条件**：このリポジトリの `main` ブランチからの実行にだけ、ロールを貸す
- **切り替えスイッチ**：リポジトリ変数 `DEPLOY_ENABLED` が `true` のときだけ動く（AWSを止めている間は `false`）
- **動作確認**：画面のタイトルを変えて push し、手動操作なしで画面が更新されることを確認した（確認後、AWSは `terraform destroy` で削除）

自動デプロイで、つまずいたこと：

- ECRへの push が `403 Forbidden` で失敗した → ロールに `ecr:BatchGetImage` が足りなかったので、権限を追加して解決
- 公開リポジトリのActionsログに、AWSのアカウントIDが出ていた → `::add-mask::` でログ上の伏せ字にして、IDが出た実行ログは削除

## つまずいたことと学び

**1. ブラウザでALBのURLが開けなかった**  
EdgeがHTTPをHTTPSに自動で切り替えていました。ALBにはHTTP(80)しか作っていないので、つながりません。さらに、`terraform output` の結果を引用符つきでコピーしていたことも原因でした。`terraform output -raw` を使い、`http://` を明示して解決しました。「接続できない」ときは、サーバー側だけでなく、**自分のブラウザ側の挙動**も疑うことを学びました。

**2. 起動直後にアラームが鳴った（誤報）**  
アプリが立ち上がる前は、正常なアプリ数が0のため、アラームが `ALARM` になりました。しばらくして `OK` に戻りました。意図的にアプリを停止して、`ALARM` と `OK` の両方のメールが届くことも確認しました。なお、メールの時刻はUTCで表示されます。

**3. Gitの中身が壊れた**  
VMを強制終了したあと、`.git/index` が壊れ、ブランチの参照ファイルが空になりました。`git clone` し直して復旧し、`diff` で差分がないことを確認しました。それ以降は、VMを閉じる前に `shutdown` し、こまめにpushするようにしています。

**4. 秘密情報を公開しない**  
`.env`、`*.tfstate`、`*.tfvars`、`backend.hcl` は `.gitignore` に入れ、`git ls-files` で追跡されていないことを確認しました。AWSのアカウントIDや自宅のIPも、図や画面写真には載せていません。

## 月額費用の目安

つけっぱなしにした場合の**概算**です（1台構成、シドニー）。AWSの公開料金と価格まとめサイトをもとに計算しました（2026年12月時点）。ALBとFargateは米国東部の単価で計算しており、シドニーはやや高い傾向があります。正確な金額は、AWS Pricing Calculatorで確認してください。

| 項目 | 月額の目安 |
|---|---|
| ALB | 約17〜23ドル |
| RDS（db.t4g.micro） | 約18ドル |
| DBのストレージ（20GB） | 約3ドル |
| Fargate（0.25vCPU・0.5GB、1台） | 約9ドル |
| パブリックIPv4（3個：ALB 2個＋アプリ1個） | 約11ドル |
| その他（ログ、Secrets Managerなど） | 1〜2ドル |

合計で**月60〜70ドル前後**です。そのため、検証のときだけ作り、終わったら `terraform destroy` で消す運用にしています。実際には、新規アカウントの無料クレジットの範囲で試しました。

## 本番ならこうする

このプロジェクトは学習用のため、次のものは省略しています。

- **HTTPS化**：ACMで証明書を取り、ALBに443番のリスナーを追加する
- **アプリをプライベートサブネットに置く**：NATゲートウェイ（有料）を使うか、VPCエンドポイントでECRやログに接続する
- **DBの削除保護とバックアップ**：`deletion_protection` を有効にし、バックアップを保持する
- **DBのマルチAZ化**：障害時に自動で切り替える
- **アクセス制限の見直し**：自宅IP限定をやめ、認証（ログイン）を付ける
- **監視の強化**：CPU、エラー率、DB接続数のアラームを追加する

## ライセンス

MIT
